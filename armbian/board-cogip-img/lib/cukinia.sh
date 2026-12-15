#!/bin/bash
# Cukinia (savoirfairelinux/cukinia, a single POSIX shell script) at a pinned
# tag, cached under ${CUKINIA_CACHE} and staged into the base overlay as
# /usr/local/bin/cukinia. The tests themselves live in the overlay
# (/etc/cukinia/cukinia.conf). Sourced by build.sh.

CUKINIA_TAG="v0.9.1"
CUKINIA_CACHE="${CUKINIA_CACHE:-${SCRIPT_DIR}/.cache/cukinia}"

# Base-hash contribution, so bumping the tag rebuilds the base.
cogip_cukinia_hash() { printf 'cukinia %s\n' "${CUKINIA_TAG}"; }

cogip_stage_cukinia() {
    local bin="${CUKINIA_CACHE}/${CUKINIA_TAG}/cukinia"
    if [ ! -s "${bin}" ]; then
        echo "Fetching cukinia ${CUKINIA_TAG}"
        mkdir -p "${bin%/*}"
        curl -fsSL -o "${bin}.tmp" \
            "https://raw.githubusercontent.com/savoirfairelinux/cukinia/${CUKINIA_TAG}/cukinia" \
            && mv "${bin}.tmp" "${bin}" \
            || { rm -f "${bin}.tmp"; echo "cukinia fetch failed" >&2; return 1; }
    fi
    install -D -m 0755 "${bin}" "${UP}/overlay/usr/local/bin/cukinia"
}
