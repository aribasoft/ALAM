from django.urls import path

from . import admin_views, onboarding, views

urlpatterns = [
    path("auth/register/", onboarding.Register.as_view()),
    path("auth/forgot-password/", onboarding.Forgot.as_view()),
    path("auth/reset-password/", onboarding.Reset.as_view()),
    path("auth/csrf/", views.Csrf.as_view()),
    path("auth/token/", views.Login.as_view()),
    path("auth/token/refresh/", views.Refresh.as_view()),
    path("auth/logout/", views.Logout.as_view()),
    path("auth/me/", views.Me.as_view()),
    path("auth/mfa/recovery-codes/", views.ReplaceCodes.as_view()),
    path("auth/mfa/disable/", views.DisableFactor.as_view()),
    path("auth/mfa/setup/", views.Setup.as_view()),
    path("auth/mfa/verify/", views.Verify.as_view()),
    path("auth/mfa/step-up/", views.StepUp.as_view()),
    path("auth/change-email/", admin_views.ChangeEmail.as_view()),
    path("auth/change-password/", admin_views.ChangePassword.as_view()),
    path("users/", admin_views.Users.as_view()),
    path("users/<uuid:id>/", admin_views.Detail.as_view()),
    path("users/<uuid:id>/set-password/", admin_views.ResetPassword.as_view()),
    path("roles/", admin_views.Roles.as_view()),
    path("audit-events/", admin_views.Audit.as_view()),
]
