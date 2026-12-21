# SPDX-License-Identifier: MIT
set -eu
# Build only the public library; probes/tests use desktop fixture paths.
build_root="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/nirayana-ios"
for platform in iphoneos iphonesimulator; do
    if [ "$platform" = iphoneos ]; then
        triple=arm64-apple-ios18.0
    else
        triple=arm64-apple-ios18.0-simulator
    fi
    sdk_path="$(xcrun --sdk "$platform" --show-sdk-path)"
    swift build --scratch-path "$build_root/$platform" --triple "$triple" \
        --sdk "$sdk_path" --target Nirayana
done
