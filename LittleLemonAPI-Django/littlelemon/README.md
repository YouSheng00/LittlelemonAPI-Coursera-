# Little Lemon API (Django + DRF + Djoser)

A fully-functioning API for the Little Lemon restaurant.

## Features & Roles
- **Auth** via Djoser + TokenAuth: `/api/users/`, `/api/users/me/`, `/token/login/`
- **Groups**: `Manager`, `Delivery crew` (others are customers)
- **Menu & Categories** with filtering, searching, ordering, pagination
- **Cart** for customers
- **Orders** for customers, managers, and delivery crew with role-based permissions
- **Throttling**: anon `10/min`, user `50/min`

## Quickstart

```bash
pipenv install
pipenv run python manage.py migrate
pipenv run python manage.py createsuperuser
pipenv run python manage.py runserver
```

### Djoser Endpoints (prefixed with `/api/` where applicable)
- `POST /api/users/` – register
- `GET /api/users/me/` – current user
- `POST /token/login/` – get auth token (send `username` + `password`)

Use the returned token as: `Authorization: Token <token>`

### Core Endpoints

**Categories**
- `GET /api/categories/`
- `POST /api/categories/` (Manager)
- `GET /api/categories/{id}/`
- `PUT/PATCH/DELETE /api/categories/{id}/` (Manager)

**Menu Items**
- `GET /api/menu-items/?search=pizza&ordering=price&category=1&featured=True`
- `POST /api/menu-items/` (Manager) – `title`, `price`, `featured`, `category_id`
- `GET /api/menu-items/{id}/`
- `PUT/PATCH/DELETE /api/menu-items/{id}/` (Manager)

**Groups**
- `GET /api/groups/manager/users` (Manager)
- `POST /api/groups/manager/users` (Manager) – body: `{ "user_id": <id> }`
- `DELETE /api/groups/manager/users/{userId}` (Manager)
- `GET /api/groups/delivery-crew/users` (Manager)
- `POST /api/groups/delivery-crew/users` (Manager) – body: `{ "user_id": <id> }`
- `DELETE /api/groups/delivery-crew/users/{userId}` (Manager)

**Cart (Customer)**
- `GET /api/cart/menu-items`
- `POST /api/cart/menu-items` – body: `{ "menuitem_id": <id>, "quantity": <int> }`
- `DELETE /api/cart/menu-items` – clears current cart

**Orders**
- `GET /api/orders` – customer: own; manager: all; delivery crew: assigned
- `POST /api/orders` – create order from current cart
- `GET /api/orders/{orderId}` – customer: own; delivery: only assigned; manager: any
- `PUT/PATCH /api/orders/{orderId}` – manager can set `delivery_crew_id` and `status` (0/1)
- `PATCH /api/orders/{orderId}` – delivery crew can set `status` only
- `DELETE /api/orders/{orderId}` – manager only

## Notes for Review Criteria
- Admin can add categories and menu items via Django admin or API (Manager group).
- Managers can set `featured` on a `MenuItem` as "item of the day".
- Filtering/pagination/sorting supported on `/api/menu-items` and `/api/orders` (ordering by date).
