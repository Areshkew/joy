#!/usr/bin/env bash
# Installs packages of Ubuntu from .deb files in a folder that the workflow keeps in its
# cache, and downloads them when the folder is empty. A mirror was once so slow that this
# took a job more than 14 minutes, so a download that takes too long starts again with
# Ubuntu's own server.
#
# Usage: bash .github/apt.sh <folder> <package>...    (as root)
set -euo pipefail
folder=$1
shift
export DEBIAN_FRONTEND=noninteractive
if ! ls "$folder"/*.deb > /dev/null 2>&1; then
    get() {
        apt-get update -q &&
            apt-get install -y -q --no-install-recommends --download-only -o Dir::Cache::archives="$1" "${@:2}"
    }
    new=$(mktemp -d)
    mkdir "$new/partial"
    if ! timeout 60 bash -c "$(declare -f get); get \"\$@\"" get "$new" "$@"; then
        echo "apt.sh: the mirror is slow or fails; trying archive.ubuntu.com"
        sed -i '/azure/d' /etc/apt/apt-mirrors.txt 2> /dev/null || true
        get "$new" "$@"
    fi
    # setup.sh, which does not run as root, writes next to it.
    sudo -u "${SUDO_USER:-root}" mkdir -p "$folder"
    cp "$new"/*.deb "$folder"
fi
dpkg --install --force-confold "$folder"/*.deb > /dev/null
