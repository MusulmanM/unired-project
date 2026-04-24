"""API URL declarations."""

from django.urls import path

from .views import rpc_endpoint

urlpatterns = [
    path("rpc/", rpc_endpoint, name="rpc-endpoint"),
]
