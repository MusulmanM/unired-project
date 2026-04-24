from __future__ import annotations

import json

from django.contrib.auth import get_user
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin

from .security import verify_signature


class RequestSignatureMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request.client_ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "")).split(",")[0].strip()

        if request.path.startswith("/admin/"):
            user = get_user(request)
            if user.is_authenticated and user.is_staff:
                allow_list = getattr(user, "ip_whitelist", lambda: [])()
                if allow_list and request.client_ip not in allow_list:
                    return JsonResponse({"detail": "Admin access denied for this IP."}, status=403)

        if request.path == "/api/rpc/" and request.method == "POST":
            username = request.headers.get("X-Client-Username", "")
            request_sign = request.headers.get("request-sign", "")
            if username and request_sign:
                try:
                    payload = json.loads(request.body.decode("utf-8"))
                except json.JSONDecodeError:
                    return JsonResponse({"detail": "Invalid JSON payload."}, status=400)
                if not verify_signature(username, payload, request_sign):
                    return JsonResponse({"detail": "Invalid request signature."}, status=403)
        return None
