from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — open to anyone, no token required."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(APIView):
    """Who the token belongs to, plus the student profile id when one exists."""

    def get(self, request):
        data = UserSerializer(request.user).data
        student = getattr(request.user, "student_profile", None)
        data["student_id"] = student.id if student else None
        data["student_number"] = student.student_number if student else None
        return Response(data)
