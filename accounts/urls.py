from django.urls import path
from . import views
from . import verification_views
from django.contrib.auth import views as auth_views

app_name = 'accounts'

urlpatterns = [
    path('signup/student/', views.signup_student, name='signup_student'),
    path('signup/landlord/', views.signup_landlord, name='signup_landlord'),
    path('login/student/', auth_views.LoginView.as_view(template_name='registration/student_login.html'), name='student_login'),
    path('login/landlord/', auth_views.LoginView.as_view(template_name='registration/landlord_login.html'), name='landlord_login'),
    path('profile/', views.profile, name='profile'),
    path('logout/', views.logout_view, name='logout'),
    path('verify/', verification_views.submit_verification, name='submit_verification'),
    path('verify/document/<int:profile_id>/<str:field>/', verification_views.view_verification_document, name='view_verification_document'),
]
