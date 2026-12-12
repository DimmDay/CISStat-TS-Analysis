"""One-page V01 protocol bytes for unittest; no pytest or test-suite imports.

This is a deterministic blank PNG/page-set double, not an SSR/pixel oracle.
The native acceptance test still runs production validators and publication.
"""

import copy
import hashlib
import io
import json
import struct
import zipfile
import zlib


def _png(width, height):
    def chunk(name, data):
        return (
            struct.pack(">I", len(data))
            + name
            + data
            + struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        )

    raster = zlib.compress((b"\0" + b"\xff\xff\xff\xff" * width) * height)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"pHYs", struct.pack(">IIB", 11811, 11811, 1))
        + chunk(b"IDAT", raster)
        + chunk(b"IEND", b"")
    )


def package_v01(payload):
    from apps.api.print_schema import resolve_print_profile

    if len(payload["sections"]) != 1:
        raise ValueError("ARP07 fixture requires exactly one V01 section")
    profile = resolve_print_profile(payload["snapshot"]["print"]["profile_id"])
    ref = payload["snapshot"]["result"]["result_ref"]
    width, height = profile["width_px"], profile["height_px"]
    png = _png(width, height)
    png_hash = hashlib.sha256(png).hexdigest()
    page = dict(
        index=1,
        filename="page-001.png",
        size_bytes=len(png),
        sha256=png_hash,
        role="V01",
        section_index=0,
        source_refs=[ref],
        unit_ids=["0:0"],
        page_role="V01",
        png_sha256=png_hash,
        width_px=width,
        height_px=height,
    )
    metadata = json.dumps(
        dict(
            schema_version="pgv.page_metadata/1",
            source_payload=payload,
            renderer_version="print-renderer/1",
            font_profile="print-fonts-dejavu/1",
            page_count=1,
            pages=[copy.deepcopy(page)],
        ),
        ensure_ascii=False,
    ).encode("utf8")
    manifest = dict(
        schema_version="pgv.print_manifest/1",
        page_set_version="pgv.page_set/1",
        set_id=payload["request_id"],
        render_version="print-renderer/1",
        metadata_filename="metadata.json",
        data_included=False,
        profile_id=profile["id"],
        width=width,
        height=height,
        ppi=300,
        unit_count=1,
        page_count=1,
        metadata=dict(
            filename="metadata.json",
            size_bytes=len(metadata),
            sha256=hashlib.sha256(metadata).hexdigest(),
        ),
        pages=[page],
        dependencies=[ref],
        intended_size_mm=dict(width=profile["width_mm"], height=profile["height_mm"]),
    )
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr(page["filename"], png)
        archive.writestr("metadata.json", metadata)
        archive.writestr("manifest.json", json.dumps(manifest).encode("utf8"))
    return out.getvalue()
