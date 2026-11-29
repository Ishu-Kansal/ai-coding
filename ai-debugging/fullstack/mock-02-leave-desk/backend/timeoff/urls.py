from django.urls import path

from . import views

# Business logic: routes the API endpoints to views.
#   employees/<id>/                 GET: one employee and their balance
#   leave/                          GET: paginated list; POST: create a request
#   leave/out/                      GET: who is out on a given date
#   leave/summary/                  GET: per-department summary for a year
#   leave/<id>/decision/            POST: approve or reject a pending request
#   leave/<id>/cancel/              POST: cancel a pending or approved request
urlpatterns = [
    path("employees/<int:employee_id>/", views.employee_detail),
    path("leave/", views.leave_collection),
    path("leave/out/", views.who_is_out),
    path("leave/summary/", views.summary),
    path("leave/<int:leave_id>/decision/", views.decide),
    path("leave/<int:leave_id>/cancel/", views.cancel),
]
