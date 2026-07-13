from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from .forms import StudentSignUpForm, LandlordSignUpForm
from .models import Profile
from django.contrib import messages
from django.contrib.auth.decorators import login_required


def signup_student(request):
    if request.method == 'POST':
        form = StudentSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Account created successfully! Please log in.")
            return redirect('accounts:student_login')
        # Surface field-specific validation errors (username taken, weak
        # password, mismatched passwords, etc.) via the messages framework,
        # since the template shows `messages` rather than `{{ form.errors }}`.
        for field_errors in form.errors.values():
            for error in field_errors:
                messages.error(request, error)
        return render(request, 'signup_student.html', {'form': form})

    form = StudentSignUpForm()
    return render(request, 'signup_student.html', {'form': form})


def signup_landlord(request):
    if request.method == 'POST':
        form = LandlordSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, '✅ Account created successfully.')
            login(request, user)
            return redirect('dashboard:home')
        messages.error(request, '⚠️ Please correct the errors below.')
        for field_errors in form.errors.values():
            for error in field_errors:
                messages.error(request, error)
        return render(request, 'signup_landlord.html', {'form': form})

    form = LandlordSignUpForm()
    return render(request, 'signup_landlord.html', {'form': form})


@login_required
def profile(request):
    profile = get_object_or_404(Profile, user=request.user)
    return render(request, 'profile.html', {'profile': profile})


def logout_view(request):
    logout(request)
    messages.success(request, '✅ You have been logged out.')
    return redirect('home')
