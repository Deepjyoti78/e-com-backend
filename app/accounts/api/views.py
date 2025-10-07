from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, viewsets, generics, permissions
from .serializers import (
    UserRegisterSerializer, 
    ProfileSerializer, 
    UpdateMobileSerializer, 
    AddressSerializer, 
    UserAddressLocationSerializer
)
from drf_yasg.utils import swagger_auto_schema
from otp.services import OTPManager, Msg91OTPService
from accounts.models import User, Address
from otp.models import OTP

class UserRegisterView(APIView):
    @swagger_auto_schema(
        tags=["Accounts"],
        request_body=UserRegisterSerializer,
        operation_description="Register a new user",
        responses={201: 'User registered successfully', 400: 'Invalid request'}
    )
    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            user_data = UserRegisterSerializer(user).data

            if not user.is_mobile_verified:
                otp_manager = OTPManager(Msg91OTPService())
                otp = otp_manager.generate_and_send(user.mobile)
                print(f"OTP sent to {user.mobile}: {otp}")
            return Response(
                {"message": "User registered successfully", "data": user_data},
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    @swagger_auto_schema(
        tags=["Accounts"],
        operation_description="Get user profile",
        responses={200: 'Profile retrieved successfully', 400: 'Invalid request'}
    )
    def get(self, request):
        serializer = ProfileSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

class UpdateMobileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Accounts"],
        request_body=UpdateMobileSerializer,
        operation_description="Update mobile number",
        responses={200: 'Mobile number updated successfully', 400: 'Invalid request'}
    )
    def post(self, request):
        serializer = UpdateMobileSerializer(data=request.data)

        if serializer.is_valid():
            user = request.user
            new_mobile = serializer.validated_data['new_mobile']
            otp = serializer.validated_data['otp']

            otp_obj = OTP.objects.filter(mobile=new_mobile, code=otp).order_by("-created_at").first()

            if not otp_obj or otp_obj.is_expired() or otp_obj.code != otp:
                return Response({"error": "Invalid or expired OTP"}, status=status.HTTP_400_BAD_REQUEST)

            if User.objects.filter(mobile=new_mobile, is_mobile_verified=True).exists():
                return Response({"error": "This mobile is already registered"}, status=status.HTTP_400_BAD_REQUEST)

            user.mobile = new_mobile
            user.is_mobile_verified = True
            user.save()

            otp_obj.is_verified = True
            otp_obj.save()

            return Response({"message": "Mobile number updated successfully"}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Address.objects.none()
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class UserDefaultAddressLocationView(generics.RetrieveUpdateAPIView):
    """
    Retrieve or Update the geolocation for the logged-in user's default address.
    """
    serializer_class = UserAddressLocationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        try:
            return Address.objects.get(user=self.request.user, is_default=True)
        except Address.DoesNotExist:
            return None

    def get(self, request, *args, **kwargs):
        address = self.get_object()
        if not address:
            return Response({"detail": "Default address not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(address)
        return Response(serializer.data)