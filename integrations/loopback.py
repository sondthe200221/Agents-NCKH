"""LocalAI's Forward RPC, restricted to one local llama-server and one model."""

import json
from concurrent.futures import ThreadPoolExecutor

import grpc
import httpx

from integrations import atlas_pb2 as pb


def start(port, model):
    upstream = f"http://127.0.0.1:{port}/v1"

    def load(data, context):
        opts = pb.Options.FromString(data)
        if opts.proxy.upstream_url.rstrip("/") not in (
            upstream,
            upstream + "/chat/completions",
        ):
            return pb.Result(message="Only the Atlas llama-server is allowed.")
        return pb.Result(success=True)

    def forward(requests, context):
        first = next(requests)
        # 5.2.0 sends an empty path when LoadModel already includes the chat endpoint.
        if first.method != "POST" or first.path not in (
            "",
            "/chat/completions",
            "/v1/chat/completions",
        ):
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Only chat completions.")
        content = bytearray(first.body_chunk)
        for item in requests:
            content.extend(item.body_chunk)
            if len(content) > 4_000_000:
                context.abort(grpc.StatusCode.RESOURCE_EXHAUSTED, "Request too large.")
        data = json.loads(content)
        if data.get("model") != model:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Unsupported model.")
        with (
            httpx.Client(trust_env=False, timeout=300) as client,
            client.stream("POST", upstream + "/chat/completions", json=data) as r,
        ):
            yield pb.Response(
                status=r.status_code,
                headers=[
                    pb.Header(
                        name="Content-Type",
                        value=r.headers.get("content-type", "application/json"),
                    )
                ],
            )
            for b in r.iter_bytes():
                if not context.is_active():
                    break
                yield pb.Response(body_chunk=b)

    def serialize(msg):
        return msg.SerializeToString()

    handlers = {
        "LoadModel": grpc.unary_unary_rpc_method_handler(
            load, response_serializer=serialize
        ),
        "Health": grpc.unary_unary_rpc_method_handler(
            lambda req, ctx: pb.Reply(message=b"OK"), response_serializer=serialize
        ),
        "Status": grpc.unary_unary_rpc_method_handler(
            lambda req, ctx: pb.Status(state=2), response_serializer=serialize
        ),
        "Forward": grpc.stream_stream_rpc_method_handler(
            forward,
            request_deserializer=pb.Request.FromString,
            response_serializer=serialize,
        ),
    }
    server = grpc.server(ThreadPoolExecutor(max_workers=3))
    server.add_generic_rpc_handlers(
        (grpc.method_handlers_generic_handler("backend.Backend", handlers),)
    )
    addr = server.add_insecure_port("127.0.0.1:0")
    server.start()
    return server, ["--external-grpc-backends", f"cloud-proxy:127.0.0.1:{addr}"]
