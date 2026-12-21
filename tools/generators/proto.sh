#!/bin/sh
set -eu
mkdir -p build/proto/java build/proto/cpp build/proto/python
protoc -Icontracts/protobuf --java_out=build/proto/java --cpp_out=build/proto/cpp --python_out=build/proto/python contracts/protobuf/*/*.proto
