from __future__ import annotations

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit
from jsonrpcserver import dispatch_to_serializable, method

from .decorators import log_rpc_call
from .serializers import (
    CardInfoSerializer,
    TransferCancelSerializer,
    TransferConfirmSerializer,
    TransferCreateSerializer,
    TransferHistorySerializer,
)
from .services import card_info, transfer_cancel, transfer_confirm, transfer_create, transfer_history, transfer_state


@method(name="card.info")
@log_rpc_call
def rpc_card_info(request: HttpRequest, **params):
    serializer = CardInfoSerializer(data=params)
    serializer.is_valid(raise_exception=True)
    return card_info(**serializer.validated_data)


@method(name="transfer.create")
@log_rpc_call
def rpc_transfer_create(request: HttpRequest, **params):
    serializer = TransferCreateSerializer(data=params)
    serializer.is_valid(raise_exception=True)
    return transfer_create(**serializer.validated_data)


@method(name="transfer.confirm")
@log_rpc_call
def rpc_transfer_confirm(request: HttpRequest, **params):
    serializer = TransferConfirmSerializer(data=params)
    serializer.is_valid(raise_exception=True)
    return transfer_confirm(**serializer.validated_data)


@method(name="transfer.cancel")
@log_rpc_call
def rpc_transfer_cancel(request: HttpRequest, **params):
    serializer = TransferCancelSerializer(data=params)
    serializer.is_valid(raise_exception=True)
    return transfer_cancel(**serializer.validated_data)


@method(name="transfer.state")
@log_rpc_call
def rpc_transfer_state(request: HttpRequest, **params):
    serializer = TransferCancelSerializer(data=params)
    serializer.is_valid(raise_exception=True)
    return transfer_state(**serializer.validated_data)


@method(name="transfer.history")
@log_rpc_call
def rpc_transfer_history(request: HttpRequest, **params):
    serializer = TransferHistorySerializer(data=params)
    serializer.is_valid(raise_exception=True)
    return transfer_history(**serializer.validated_data)


@csrf_exempt
@require_POST
@ratelimit(key="ip", rate="5/m", method="POST", block=True)
def rpc_endpoint(request: HttpRequest) -> HttpResponse:
    try:
        body = request.body.decode("utf-8")
    except UnicodeDecodeError:
        return JsonResponse({"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}}, status=400)

    try:
        response = dispatch_to_serializable(body, context=request)
        return JsonResponse(response, safe=not isinstance(response, list))
    except Exception as exc:
        return JsonResponse(
            {"jsonrpc": "2.0", "error": {"code": 32706, "message": str(exc)}},
            status=400,
        )
