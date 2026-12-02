from django.shortcuts import render


def settings_page(request):
    return render(request, "settings_app/settings.html")