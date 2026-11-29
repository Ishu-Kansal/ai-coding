from django.urls import path

from . import views

# Routes under the rma app. Each returns path maps to its view. The paths are relative to the prefix that
# config/urls.py mounts this app under.
urlpatterns = [
    path("returns/", views.returns_collection),
    path("returns/summary/", views.summary),
    path("returns/<int:return_id>/", views.return_detail),
    path("returns/<int:return_id>/items/", views.add_item),
    path("returns/<int:return_id>/transition/", views.transition),
]
