from django.contrib.admin.views.decorators import staff_member_required


def staff_only(get_response):
    protected = staff_member_required(get_response)

    def middleware(request):
        if request.path_info.startswith("/admin/"):
            return get_response(request)
        return protected(request)

    return middleware
