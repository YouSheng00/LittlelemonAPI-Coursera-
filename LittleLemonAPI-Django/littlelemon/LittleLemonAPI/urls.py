from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CategoryViewSet, MenuItemViewSet,
    ManagerGroupUsers, ManagerGroupUserDetail,
    DeliveryCrewGroupUsers, DeliveryCrewGroupUserDetail,
    CartView, OrdersView, SingleOrderView
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'menu-items', MenuItemViewSet, basename='menuitem')

urlpatterns = [
    path('', include(router.urls)),

    # Group management
    path('groups/manager/users', ManagerGroupUsers.as_view(), name='manager-users'),
    path('groups/manager/users/<int:user_id>', ManagerGroupUserDetail.as_view(), name='manager-users-detail'),
    path('groups/delivery-crew/users', DeliveryCrewGroupUsers.as_view(), name='delivery-crew-users'),
    path('groups/delivery-crew/users/<int:user_id>', DeliveryCrewGroupUserDetail.as_view(), name='delivery-crew-users-detail'),

    # Cart
    path('cart/menu-items', CartView.as_view(), name='cart'),

    # Orders
    path('orders', OrdersView.as_view(), name='orders'),
    path('orders/<int:order_id>', SingleOrderView.as_view(), name='single-order'),
]
