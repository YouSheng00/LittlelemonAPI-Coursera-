from django.contrib.auth.models import User, Group
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, generics, status, filters
from rest_framework.response import Response
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from .models import Category, MenuItem, Cart, Order, OrderItem
from .serializers import (
    UserSerializer, CategorySerializer, MenuItemSerializer,
    CartSerializer, OrderSerializer, OrderItemSerializer
)
from .permissions import IsManager, IsDeliveryCrew, AllowGetOnlyForNonManagers

# --------- Categories ---------
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title']
    ordering_fields = ['title']

    def get_permissions(self):
        # Only managers can write; everyone authenticated can read
        if self.request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated()]

# --------- Menu Items ---------
class MenuItemViewSet(viewsets.ModelViewSet):
    queryset = MenuItem.objects.select_related('category').all()
    serializer_class = MenuItemSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'featured']
    search_fields = ['title', 'category__title']
    ordering_fields = ['price', 'title']

    def get_permissions(self):
        # GET for authenticated users; write restricted to managers
        if self.request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            return [IsAuthenticated(), IsManager()]
        return [IsAuthenticated()]

# --------- Group Management ---------
class ManagerGroupUsers(generics.ListCreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsManager]

    def get_queryset(self):
        return User.objects.filter(groups__name='Manager')

    def create(self, request, *args, **kwargs):
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({'detail': 'user_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        user = get_object_or_404(User, id=user_id)
        group, _ = Group.objects.get_or_create(name='Manager')
        group.user_set.add(user)
        return Response({'detail': 'User added to Manager group'}, status=status.HTTP_201_CREATED)

class ManagerGroupUserDetail(generics.DestroyAPIView):
    permission_classes = [IsAuthenticated, IsManager]

    def delete(self, request, user_id):
        group = Group.objects.filter(name='Manager').first()
        if not group:
            return Response({'detail': 'Group not found'}, status=status.HTTP_404_NOT_FOUND)
        try:
            user = group.user_set.get(id=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        group.user_set.remove(user)
        return Response({'detail': 'User removed from Manager group'}, status=status.HTTP_200_OK)

class DeliveryCrewGroupUsers(generics.ListCreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsManager]

    def get_queryset(self):
        return User.objects.filter(groups__name='Delivery crew')

    def create(self, request, *args, **kwargs):
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({'detail': 'user_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        user = get_object_or_404(User, id=user_id)
        group, _ = Group.objects.get_or_create(name='Delivery crew')
        group.user_set.add(user)
        return Response({'detail': 'User added to Delivery crew group'}, status=status.HTTP_201_CREATED)

class DeliveryCrewGroupUserDetail(generics.DestroyAPIView):
    permission_classes = [IsAuthenticated, IsManager]

    def delete(self, request, user_id):
        group = Group.objects.filter(name='Delivery crew').first()
        if not group:
            return Response({'detail': 'Group not found'}, status=status.HTTP_404_NOT_FOUND)
        try:
            user = group.user_set.get(id=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        group.user_set.remove(user)
        return Response({'detail': 'User removed from Delivery crew group'}, status=status.HTTP_200_OK)

# --------- Cart ---------
class CartView(generics.ListCreateAPIView):
    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user).select_related('menuitem')

    def delete(self, request, *args, **kwargs):
        Cart.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_200_OK)

# --------- Orders ---------
class OrdersView(generics.ListCreateAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Order.objects.all().select_related('user', 'delivery_crew').prefetch_related('order_items__menuitem')
        if user.groups.filter(name='Manager').exists():
            return qs  # Manager sees all
        if user.groups.filter(name='Delivery crew').exists():
            return qs.filter(delivery_crew=user)  # Delivery crew sees assigned
        return qs.filter(user=user)  # Customer sees own

    def create(self, request, *args, **kwargs):
        # Customer: create order from their cart
        cart_items = Cart.objects.filter(user=request.user).select_related('menuitem')
        if not cart_items.exists():
            return Response({'detail': 'Cart is empty'}, status=status.HTTP_400_BAD_REQUEST)
        order = Order.objects.create(user=request.user, status=0, total=0)
        total = 0
        order_items = []
        for c in cart_items:
            oi = OrderItem(
                order=order,
                menuitem=c.menuitem,
                quantity=c.quantity,
                unit_price=c.unit_price,
                price=c.price
            )
            total += c.price
            order_items.append(oi)
        OrderItem.objects.bulk_create(order_items)
        order.total = total
        order.save()
        cart_items.delete()
        serializer = self.get_serializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class SingleOrderView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = 'order_id'

    def get_queryset(self):
        return Order.objects.select_related('user', 'delivery_crew').prefetch_related('order_items__menuitem')

    def get_object(self):
        order = super().get_object()
        user = self.request.user
        # Customers can only see their own orders
        if not (user.groups.filter(name='Manager').exists() or user.groups.filter(name='Delivery crew').exists() or user == order.user):
            # 403 for forbidden access with valid token to others' resources
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('You do not have permission to access this order.')
        # Delivery crew can only access orders assigned to them
        if user.groups.filter(name='Delivery crew').exists() and order.delivery_crew_id != user.id:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('This order is not assigned to you.')
        return order

    def update(self, request, *args, **kwargs):
        order = self.get_object()
        user = request.user

        # Delivery crew: can only update status
        if user.groups.filter(name='Delivery crew').exists():
            if 'status' not in request.data or any(k not in ['status'] for k in request.data.keys()):
                return Response({'detail': 'Delivery crew can only update the status'}, status=status.HTTP_403_FORBIDDEN)
            status_val = request.data.get('status')
            if status_val not in [0, 1, '0', '1']:
                return Response({'detail': 'Status must be 0 or 1'}, status=status.HTTP_400_BAD_REQUEST)
            order.status = int(status_val)
            order.save()
            return Response(self.get_serializer(order).data, status=status.HTTP_200_OK)

        # Manager: can set delivery_crew and status
        if user.groups.filter(name='Manager').exists():
            data = {}
            if 'delivery_crew_id' in request.data:
                crew_id = request.data.get('delivery_crew_id')
                try:
                    crew = User.objects.get(id=crew_id)
                except User.DoesNotExist:
                    return Response({'detail': 'delivery_crew_id not found'}, status=status.HTTP_404_NOT_FOUND)
                if not crew.groups.filter(name='Delivery crew').exists():
                    return Response({'detail': 'User is not in Delivery crew group'}, status=status.HTTP_400_BAD_REQUEST)
                data['delivery_crew_id'] = crew.id
                order.delivery_crew = crew
            if 'status' in request.data:
                s = request.data.get('status')
                if s not in [0, 1, '0', '1']:
                    return Response({'detail': 'Status must be 0 or 1'}, status=status.HTTP_400_BAD_REQUEST)
                order.status = int(s)
            order.save()
            return Response(self.get_serializer(order).data, status=status.HTTP_200_OK)

        # Customers cannot update/delete orders
        return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)

    def delete(self, request, *args, **kwargs):
        user = request.user
        if user.groups.filter(name='Manager').exists():
            return super().delete(request, *args, **kwargs)
        return Response({'detail': 'Only managers can delete orders'}, status=status.HTTP_403_FORBIDDEN)
