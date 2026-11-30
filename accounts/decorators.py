from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

def farmer_required(view_func):
    @login_required
    def wrapped_view(request, *args, **kwargs):
        if not hasattr(request.user, 'farmer_profile'):
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapped_view

def buyer_required(view_func):
    @login_required
    def wrapped_view(request, *args, **kwargs):
        if not hasattr(request.user, 'buyer_profile'):
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapped_view

def admin_required(view_func):
    @login_required
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_staff:
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapped_view
