from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import LogoutSerializer, RegisterSerializer, UserSerializer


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


class LogoutView(APIView):
    """
    POST /api/auth/logout/

    Send the refresh token. It is blacklisted, so refresh no longer works.
    The current access token may still work until it expires (up to 60 minutes).
    Clients should discard both tokens after logout.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Logged out. Refresh token is no longer valid."}, status=status.HTTP_200_OK)
