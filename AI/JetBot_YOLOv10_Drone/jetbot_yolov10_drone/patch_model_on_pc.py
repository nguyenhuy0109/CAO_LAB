#!/usr/bin/env python3
"""Reproduce the exact single-class Mod fix on a PC with ONNX and NumPy.

This is NOT a general YOLOv10 converter. The source hash is intentionally fixed.
The bundled drone_modfix.onnx is already patched; do not run this on the Nano.
"""
import argparse
import hashlib
import json
from pathlib import Path

SOURCE_SHA256 = '4ae8abfb01349c8a638b33878bf733c3079600b4a7cd2373efdd4a705e28b9c3'


def patch(source, destination):
    import numpy as np
    import onnx
    from onnx import helper, numpy_helper
    source, destination = Path(source), Path(destination)
    if destination.exists():
        raise ValueError('Destination already exists; choose a new filename')
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError('This patch only applies to the inspected uploaded model')
    model = onnx.load(str(source))
    onnx.checker.check_model(model)
    mods = [(i, node) for i, node in enumerate(model.graph.node) if node.op_type == 'Mod']
    if len(mods) != 1:
        raise ValueError('Expected exactly one Mod node')
    index, node = mods[0]
    producers = {output: n for n in model.graph.node for output in n.output}
    divisor_node = producers[node.input[1]]
    if divisor_node.op_type != 'Constant':
        raise ValueError('Expected a constant divisor')
    divisor = numpy_helper.to_array(helper.get_attribute_value(divisor_node.attribute[0]))
    topk = producers[node.input[0]]
    if divisor.dtype != np.int64 or divisor.size != 1 or int(divisor) != 1:
        raise ValueError('Expected integer modulo one')
    if topk.op_type != 'TopK' or topk.output[1] != node.input[0]:
        raise ValueError('Dividend must be the integer indices from TopK')
    k_node = producers[topk.input[1]]
    k = numpy_helper.to_array(helper.get_attribute_value(k_node.attribute[0]))
    if k.size != 1 or int(k.reshape(-1)[0]) != 300:
        raise ValueError('Expected static TopK=300')
    original_node_name = node.name
    replacement = helper.make_node(
        'Constant', [], list(node.output), name=node.name + '_single_class_zero',
        value=numpy_helper.from_array(np.zeros((1, 300), dtype=np.int64)))
    # All learned weights and all other nodes remain byte-identical.
    model.graph.node[index].CopyFrom(replacement)
    prop = model.metadata_props.add()
    prop.key = 'jetbot_compatibility_patch'
    prop.value = 'Replace integer TopK indices modulo 1 with INT64 zeros [1,300]; TRT8.2 target; GPU test pending.'
    onnx.checker.check_model(model)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('xb') as f:
        f.write(model.SerializeToString())
    return {
        'source_sha256': SOURCE_SHA256,
        'patched_sha256': hashlib.sha256(destination.read_bytes()).hexdigest(),
        'changed_node': original_node_name,
        'replacement': 'Constant INT64 zeros [1,300]',
        'reason': 'TopK emits integers, and any integer modulo 1 is zero',
        'onnx_checker': 'passed',
        'tensorrt_gpu_validation': 'pending on Jetson Nano'
    }


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True)
    p.add_argument('--output', default='drone_modfix.onnx')
    args = p.parse_args()
    print(json.dumps(patch(args.source, args.output), indent=2))
