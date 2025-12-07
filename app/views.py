# views.py — Improved & Simplified (No try-except)
import secrets
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import transaction
from django.http import HttpResponseRedirect
from django.http import HttpResponse
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from django.shortcuts import render, redirect,get_object_or_404
from django.urls import reverse
from django.utils import timezone

from app.forms import UserMf, ProfileMf
from app.models import Profile

User = get_user_model()


# -----------------------------
# HOME PAGE
# -----------------------------
def home(request):
    username = request.session.get('username') if request.user.is_authenticated else None
    return render(request, 'home.html', {'username': username})


# -----------------------------
# REGISTRATION
# -----------------------------
def registration(request):
    EUMFO=UserMf()
    EPMFO=ProfileMf()
    d={'EUMFO':EUMFO,'EPMFO':EPMFO}

    if request.method=='POST' and request.FILES:
        NMUMFDO=UserMf(request.POST)
        NMPMFDO=ProfileMf(request.POST,request.FILES)
        if NMUMFDO.is_valid() and NMPMFDO.is_valid():
            MUMFDO=NMUMFDO.save(commit=False)
            pw=NMUMFDO.cleaned_data['password']
            MUMFDO.set_password(pw)
            MUMFDO.save()
            # DONE USER
            # START USER
            MPMFDO=NMPMFDO.save(commit=False)
            MPMFDO.username=MUMFDO
            MPMFDO.save()
            send_mail(
                'Registration',
                'Your registration is success full',
                'harshadvalidjango@gmail.com',
                [MUMFDO.email],
                fail_silently=False
            )

            return HttpResponse('registration is succeffull')
        return HttpResponseRedirect(reverse('user_login'))


    return render(request,'registration.html',d)


# -----------------------------
# LOGIN
# -----------------------------
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('un')
        password = request.POST.get('pw')
        AUO=authenticate(username=username,password=password)
        if AUO:
            if AUO.is_active:
                login(request,AUO)
                request.session['username']=username
                return HttpResponseRedirect(reverse('home'))
            else:
                return HttpResponse("Not Valid user")
        else:
            return HttpResponse("Invalid Username or Password Check And Apply ")
    return render(request, 'user_login.html')

# -----------------------------
# LOGOUT
# -----------------------------
@login_required
def user_logout(request):
    logout(request)
    request.session.flush()
    return redirect('home')


# -----------------------------
# DISPLAY PROFILE
# -----------------------------
@login_required
def display_data(request):
    user = request.user
    profile = get_object_or_404(Profile, username=user)
    return render(request, 'display_data.html', {'UO': user, 'PO': profile})


# -----------------------------
# CHANGE PASSWORD (LOGGED IN)
# -----------------------------
@login_required
def change_password(request):

    if request.method=='POST':
        pw=request.POST.get('password')

        un=request.session.get('username')
        UO=User.objects.get(username=un)

        UO.set_password(pw)
        UO.save()
        return HttpResponse('password is changed successfully')

    return render(request,'change_password.html')


# ======================================================
#                FORGOT PASSWORD WITH OTP
# ======================================================
OTP_KEY = "otp"
OTP_EMAIL = "otp_email"
OTP_EXPIRE = "otp_expire"


# -----------------------------
# STEP 1 — Enter Email → Send OTP
# -----------------------------
def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')

        users = User.objects.filter(email=email)

        if not users.exists():
            messages.error(request, "Email not registered.")
            return redirect('forgot_password')

        # If multiple accounts share same email
        if users.count() > 1:
            messages.error(request, "Multiple accounts use this email. Contact admin.")
            return redirect('forgot_password')

        # Generate OTP
        otp = str(secrets.randbelow(900000) + 100000)
        expire = (timezone.now() + timedelta(minutes=5)).timestamp()

        request.session[OTP_KEY] = otp
        request.session[OTP_EMAIL] = email
        request.session[OTP_EXPIRE] = expire

        # Send OTP silently
        send_mail(
            "Password Reset OTP",
            f"Your OTP is {otp}. Valid for 5 minutes.",
            "no-reply@example.com",
            [email],
            fail_silently=True,
        )

        messages.success(request, "OTP sent to your email.")
        return redirect('verify_otp')

    return render(request, 'forgot_password.html')


# -----------------------------
# STEP 2 — Verify OTP
# -----------------------------
def verify_otp(request):
    if request.method == 'POST':
        entered = request.POST.get('otp')
        saved = request.session.get(OTP_KEY)
        expire = request.session.get(OTP_EXPIRE)

        # Missing session values
        if not saved or not expire:
            messages.error(request, "OTP session expired. Try again.")
            return redirect('forgot_password')

        # Expired
        if timezone.now().timestamp() > float(expire):
            request.session.flush()
            messages.error(request, "OTP expired. Request new one.")
            return redirect('forgot_password')

        # Match
        if entered == saved:
            messages.success(request, "OTP verified. Set new password.")
            return redirect('reset_password')

        messages.error(request, "Invalid OTP.")

    return render(request, 'verify_otp.html')


# -----------------------------
# STEP 3 — Reset Password
# -----------------------------
def reset_password(request):
    if request.method == 'POST':
        pw = request.POST.get('pw')
        cpw = request.POST.get('cpw')
        email = request.session.get(OTP_EMAIL)

        if not pw or not cpw:
            messages.error(request, "Enter both password fields.")
            return redirect('reset_password')

        if pw != cpw:
            messages.error(request, "Passwords do not match.")
            return redirect('reset_password')

        users = User.objects.filter(email=email)

        if not users.exists():
            messages.error(request, "User not found.")
            return redirect('forgot_password')

        if users.count() > 1:
            messages.error(request, "Multiple accounts found for this email.")
            return redirect('forgot_password')

        # Validate password
        password_errors = False
        try:
            validate_password(pw)
        except ValidationError as e:
            password_errors = " ".join(e.messages)

        if password_errors:
            messages.error(request, password_errors)
            return redirect('reset_password')

        user = users.first()
        user.set_password(pw)
        user.save()

        request.session.flush()

        messages.success(request, "Password reset successful! Log in.")
        return HttpResponseRedirect(reverse('user_login'))

    return render(request, 'reset_password.html')
