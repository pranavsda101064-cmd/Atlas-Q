from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import onnx
from onnx import TensorProto, helper

from atlasq.datasets.faultseg import sha256sum
from atlasq.paths import portable_path

DTYPE_NAMES = {value: name for name, value in TensorProto.DataType.items()}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect an ONNX graph for SiMa handoff.")
    parser.add_argument("--onnx", type=Path, default=Path("artifacts/models/faultseg_yolov8n.onnx"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/sima"))
    parser.add_argument(
        "--watch-ops",
        default="NonMaxSuppression,GridSample,Einsum,Resize,TopK,ScatterND",
    )
    return parser.parse_args()


def shape_of(value_info: Any) -> list[Any]:
    tensor_type = value_info.type.tensor_type
    dims = []
    for dimension in tensor_type.shape.dim:
        if dimension.HasField("dim_value"):
            dims.append(dimension.dim_value)
        elif dimension.HasField("dim_param"):
            dims.append(dimension.dim_param)
        else:
            dims.append(None)
    return dims


def jsonable(value: Any) -> Any:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if hasattr(value, "tolist"):
        return value.tolist()
    return value


def watched_nodes(graph: Any, watch: list[str]) -> list[dict[str, Any]]:
    payload = []
    for node in graph.node:
        if node.op_type not in watch:
            continue
        attributes = {
            attribute.name: jsonable(helper.get_attribute_value(attribute))
            for attribute in node.attribute
        }
        payload.append(
            {
                "name": node.name,
                "op_type": node.op_type,
                "inputs": list(node.input),
                "outputs": list(node.output),
                "attributes": attributes,
            }
        )
    return payload


def main() -> None:
    args = parse_args()
    onnx_path = args.onnx.resolve()
    if not onnx_path.exists():
        raise FileNotFoundError(onnx_path)
    model = onnx.load(str(onnx_path))
    graph = model.graph

    op_counts = Counter(node.op_type for node in graph.node)
    watch = [item.strip() for item in args.watch_ops.split(",") if item.strip()]
    watched = {name: op_counts.get(name, 0) for name in watch}
    dynamic = []
    for value_info in list(graph.input) + list(graph.output):
        dims = shape_of(value_info)
        if any(isinstance(dim, str) or dim is None for dim in dims):
            dynamic.append({"name": value_info.name, "shape": dims})

    payload = {
        "stage": "onnx_inspection",
        "created_at": datetime.now(UTC).isoformat(),
        "onnx": portable_path(onnx_path),
        "onnx_sha256": sha256sum(onnx_path),
        "size_bytes": onnx_path.stat().st_size,
        "ir_version": model.ir_version,
        "producer": f"{model.producer_name} {model.producer_version}".strip(),
        "opsets": [{"domain": item.domain or "ai.onnx", "version": item.version} for item in model.opset_import],
        "inputs": [
            {
                "name": value_info.name,
                "shape": shape_of(value_info),
                "dtype": DTYPE_NAMES.get(value_info.type.tensor_type.elem_type, "unknown"),
            }
            for value_info in graph.input
        ],
        "outputs": [
            {
                "name": value_info.name,
                "shape": shape_of(value_info),
                "dtype": DTYPE_NAMES.get(value_info.type.tensor_type.elem_type, "unknown"),
            }
            for value_info in graph.output
        ],
        "node_count": len(graph.node),
        "initializer_count": len(graph.initializer),
        "op_counts": dict(sorted(op_counts.items())),
        "watched_ops": watched,
        "watched_nodes": watched_nodes(graph, watch),
        "dynamic_shapes": dynamic,
        "notes": [
            "Inspection only. It does not prove SiMa compiler support.",
            "Watched ops are candidates for review, not automatically unsupported.",
        ],
    }
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    destination = output / "faultseg_yolov8n_onnx_inspection.json"
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
