from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

# Magic-byte signatures for the file types we accept. The upload form's
# `content_type` field is sent by the browser and is trivially spoofable,
# so we sniff the real bytes instead of trusting it.
_SIGNATURES = {
    b'\xff\xd8\xff': 'image/jpeg',
    b'\x89PNG\r\n\x1a\n': 'image/png',
    b'%PDF-': 'application/pdf',
}
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.pdf'}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def _sniff_file_type(uploaded_file):
    """Return a matched mime type by inspecting the first bytes of the
    file, or None if it doesn't match any allowed signature."""
    header = uploaded_file.read(8)
    uploaded_file.seek(0)
    for signature, mime in _SIGNATURES.items():
        if header.startswith(signature):
            return mime
    return None


@login_required
def submit_verification(request):
    profile = request.user.profile

    if profile.role != 'landlord':
        messages.error(request, "Only landlords need to submit verification.")
        return redirect('dashboard:home')

    if profile.verification_status == 'verified':
        messages.info(request, "Your account is already verified.")
        return redirect('dashboard:home')

    if request.method == 'POST':
        national_id = request.FILES.get('national_id')
        water_bill = request.FILES.get('water_bill')

        if not national_id or not water_bill:
            messages.error(request, "Please upload both your National ID and Water Bill.")
            return render(request, 'accounts/submit_verification.html', {'profile': profile})

        for f in [national_id, water_bill]:
            if f.size > MAX_UPLOAD_BYTES:
                messages.error(request, f"{f.name} must be under 5MB.")
                return render(request, 'accounts/submit_verification.html', {'profile': profile})

            import os
            ext = os.path.splitext(f.name)[1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                messages.error(request, f"{f.name} must be a JPG, PNG, or PDF file.")
                return render(request, 'accounts/submit_verification.html', {'profile': profile})

            # Validate the actual file content, not just the extension or
            # the client-supplied content_type header.
            if _sniff_file_type(f) is None:
                messages.error(
                    request,
                    f"{f.name} doesn't look like a valid JPG, PNG, or PDF file."
                )
                return render(request, 'accounts/submit_verification.html', {'profile': profile})

        profile.national_id = national_id
        profile.water_bill = water_bill
        profile.verification_status = 'pending'
        profile.save()

        messages.success(request, "Documents submitted! We will verify your account within 24-48 hours.")
        return redirect('dashboard:home')

    return render(request, 'accounts/submit_verification.html', {'profile': profile})


@login_required
def view_verification_document(request, profile_id, field):
    """Serve a landlord's verification document only to that landlord
    themselves or to staff reviewers — never as a raw, guessable media URL.
    """
    from django.http import FileResponse, Http404
    from django.shortcuts import get_object_or_404
    from .models import Profile

    if field not in ('national_id', 'water_bill'):
        raise Http404()

    profile = get_object_or_404(Profile, id=profile_id)

    if not (request.user.is_staff or profile.user_id == request.user.id):
        raise Http404()

    file_field = getattr(profile, field)
    if not file_field:
        raise Http404()

    return FileResponse(file_field.open('rb'), filename=file_field.name.split('/')[-1])
