from django.urls import path
from .views import IntakeView

urlpatterns = [
    path('intake/', IntakeView.as_view(), name='intake'),
]
