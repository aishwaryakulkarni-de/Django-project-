from django.shortcuts import render


def home(request):
    """A short welcome page so the project is not only JSON."""
    return render(request, "home.html")
