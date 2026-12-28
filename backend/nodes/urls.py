from django.urls import path

from . import views as v

urlpatterns = [
    path("nodes/", v.Nodes.as_view()),
    path("nodes/<uuid:id>/", v.Detail.as_view()),
    path("nodes/<uuid:id>/credentials/", v.Credential.as_view()),
    path("nodes/<uuid:id>/host-key/discover/", v.Discover.as_view()),
    path("nodes/<uuid:id>/host-key/confirm/", v.Confirm.as_view()),
    path("nodes/<uuid:id>/test-connection/", v.TestConnection.as_view()),
    path("nodes/<uuid:id>/collect-info/", v.Collect.as_view()),
    path("nodes/<uuid:id>/metrics/", v.Metrics.as_view()),
    path("probes/<uuid:id>/", v.Probe.as_view()),
    path("node-groups/", v.Groups.as_view()),
    path("node-groups/<uuid:id>/", v.Group.as_view()),
    path("dashboard/summary/", v.Summary.as_view()),
]
