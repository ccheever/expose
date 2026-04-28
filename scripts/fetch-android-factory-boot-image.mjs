#!/usr/bin/env node
// Expose OS - range-fetch boot.img from a Google Android factory image
// @ref LLP 0116#m1-tensor-kernel-source-build - M1 needs the active stock boot.img without downloading a full factory zip.

import { createHash } from "node:crypto";
import { createWriteStream } from "node:fs";
import { mkdir } from "node:fs/promises";
import { dirname } from "node:path";
import { Readable, Transform } from "node:stream";
import { pipeline } from "node:stream/promises";

const ZIP_EOCD = 0x06054b50;
const ZIP64_EOCD_LOCATOR = 0x07064b50;
const ZIP64_EOCD = 0x06064b50;
const ZIP_CENTRAL_ENTRY = 0x02014b50;
const ZIP_LOCAL_HEADER = 0x04034b50;
const ZIP64_EXTRA = 0x0001;
const UINT32_MAX = 0xffffffff;
const UINT16_MAX = 0xffff;
const TAIL_BYTES = 1024 * 1024;

function usage() {
  console.error(`Usage: ${process.argv[1]} <factory-image-url> <output-boot-img>

Fetches only boot.img from a Google Android factory image zip by using HTTP
range requests. This works for the current Pixel factory-image shape:

  outer factory zip
    stored image-DEVICE-BUILD.zip
      stored boot.img

It intentionally fails if either layer is compressed, because fetching a
compressed inner zip member would require downloading the full member first.`);
}

if (process.argv.length !== 4 || process.argv.includes("-h") || process.argv.includes("--help")) {
  usage();
  process.exit(process.argv.length === 4 ? 0 : 1);
}

const factoryUrl = process.argv[2];
const outputPath = process.argv[3];

function asNumber(value, label) {
  if (value > BigInt(Number.MAX_SAFE_INTEGER)) {
    throw new Error(`${label} is too large for safe JavaScript integer arithmetic: ${value}`);
  }
  return Number(value);
}

function readUInt64LE(buffer, offset) {
  return buffer.readBigUInt64LE(offset);
}

function decodeName(buffer) {
  return buffer.toString("utf8");
}

async function fetchHead(url) {
  const response = await fetch(url, {
    method: "HEAD",
    headers: {
      "Accept-Encoding": "identity",
    },
  });
  if (!response.ok) {
    throw new Error(`HEAD ${url} failed: ${response.status} ${response.statusText}`);
  }
  const length = response.headers.get("x-identity-content-length") || response.headers.get("content-length");
  if (!length) {
    throw new Error(`HEAD ${url} did not return Content-Length`);
  }
  return {
    length: Number(length),
    etag: response.headers.get("etag") || "",
    lastModified: response.headers.get("last-modified") || "",
  };
}

async function fetchRange(url, start, end) {
  const response = await fetch(url, {
    headers: {
      "Accept-Encoding": "identity",
      Range: `bytes=${start}-${end}`,
    },
  });
  if (response.status !== 206) {
    throw new Error(`Range ${start}-${end} returned ${response.status}, expected 206`);
  }
  const arrayBuffer = await response.arrayBuffer();
  const buffer = Buffer.from(arrayBuffer);
  const expected = end - start + 1;
  if (buffer.length !== expected) {
    throw new Error(`Range ${start}-${end} returned ${buffer.length} bytes, expected ${expected}`);
  }
  return buffer;
}

async function fetchRangeToFile(url, start, end, path) {
  const response = await fetch(url, {
    headers: {
      "Accept-Encoding": "identity",
      Range: `bytes=${start}-${end}`,
    },
  });
  if (response.status !== 206) {
    throw new Error(`Range ${start}-${end} returned ${response.status}, expected 206`);
  }

  await mkdir(dirname(path), { recursive: true });

  const hash = createHash("sha256");
  let bytes = 0;
  const transform = new TransformHash(hash, (chunk) => {
    bytes += chunk.length;
  });
  await pipeline(
    Readable.fromWeb(response.body),
    transform,
    createWriteStream(path),
  );

  const expected = end - start + 1;
  if (bytes !== expected) {
    throw new Error(`Wrote ${bytes} bytes to ${path}, expected ${expected}`);
  }
  return {
    bytes,
    sha256: hash.digest("hex"),
  };
}

class TransformHash extends Transform {
  constructor(hash, onChunk) {
    super();
    this.hash = hash;
    this.onChunk = onChunk;
  }

  _transform(chunk, encoding, callback) {
    this.hash.update(chunk);
    this.onChunk(chunk);
    callback(null, chunk);
  }
}

function parseZip64Extra(extra, entry) {
  let offset = 0;
  while (offset + 4 <= extra.length) {
    const id = extra.readUInt16LE(offset);
    const size = extra.readUInt16LE(offset + 2);
    offset += 4;
    const dataEnd = offset + size;
    if (dataEnd > extra.length) {
      throw new Error(`Malformed extra field for ${entry.name}`);
    }
    if (id === ZIP64_EXTRA) {
      let dataOffset = offset;
      if (entry.uncompressedSize === UINT32_MAX) {
        entry.uncompressedSize = asNumber(readUInt64LE(extra, dataOffset), `${entry.name} uncompressed size`);
        dataOffset += 8;
      }
      if (entry.compressedSize === UINT32_MAX) {
        entry.compressedSize = asNumber(readUInt64LE(extra, dataOffset), `${entry.name} compressed size`);
        dataOffset += 8;
      }
      if (entry.localHeaderOffset === UINT32_MAX) {
        entry.localHeaderOffset = asNumber(readUInt64LE(extra, dataOffset), `${entry.name} local header offset`);
      }
      return;
    }
    offset = dataEnd;
  }
}

function parseCentralDirectory(buffer) {
  const entries = [];
  let offset = 0;
  while (offset < buffer.length) {
    const signature = buffer.readUInt32LE(offset);
    if (signature !== ZIP_CENTRAL_ENTRY) {
      throw new Error(`Bad central directory signature at ${offset}: 0x${signature.toString(16)}`);
    }

    const compressionMethod = buffer.readUInt16LE(offset + 10);
    const compressedSize32 = buffer.readUInt32LE(offset + 20);
    const uncompressedSize32 = buffer.readUInt32LE(offset + 24);
    const nameLength = buffer.readUInt16LE(offset + 28);
    const extraLength = buffer.readUInt16LE(offset + 30);
    const commentLength = buffer.readUInt16LE(offset + 32);
    const localHeaderOffset32 = buffer.readUInt32LE(offset + 42);
    const nameStart = offset + 46;
    const extraStart = nameStart + nameLength;
    const commentStart = extraStart + extraLength;
    const nextOffset = commentStart + commentLength;

    if (nextOffset > buffer.length) {
      throw new Error(`Central directory entry overruns buffer at ${offset}`);
    }

    const entry = {
      name: decodeName(buffer.subarray(nameStart, extraStart)),
      compressionMethod,
      compressedSize: compressedSize32,
      uncompressedSize: uncompressedSize32,
      localHeaderOffset: localHeaderOffset32,
    };
    parseZip64Extra(buffer.subarray(extraStart, commentStart), entry);
    entries.push(entry);
    offset = nextOffset;
  }
  return entries;
}

function findEndOfCentralDirectory(tail) {
  for (let offset = tail.length - 22; offset >= 0; offset -= 1) {
    if (tail.readUInt32LE(offset) === ZIP_EOCD) {
      return offset;
    }
  }
  throw new Error("Could not find ZIP end-of-central-directory record");
}

async function readZipIndex(url, archiveStart, archiveSize, label) {
  const tailSize = Math.min(TAIL_BYTES, archiveSize);
  const tailStartInArchive = archiveSize - tailSize;
  const tail = await fetchRange(
    url,
    archiveStart + tailStartInArchive,
    archiveStart + archiveSize - 1,
  );

  const eocdOffsetInTail = findEndOfCentralDirectory(tail);
  const eocdOffsetInArchive = tailStartInArchive + eocdOffsetInTail;
  let centralDirectorySize = tail.readUInt32LE(eocdOffsetInTail + 12);
  let centralDirectoryOffset = tail.readUInt32LE(eocdOffsetInTail + 16);
  const entryCount = tail.readUInt16LE(eocdOffsetInTail + 10);

  if (
    centralDirectorySize === UINT32_MAX ||
    centralDirectoryOffset === UINT32_MAX ||
    entryCount === UINT16_MAX
  ) {
    const locatorOffsetInTail = eocdOffsetInTail - 20;
    if (locatorOffsetInTail < 0 || tail.readUInt32LE(locatorOffsetInTail) !== ZIP64_EOCD_LOCATOR) {
      throw new Error(`${label}: ZIP64 EOCD locator not found`);
    }
    const zip64EocdOffset = asNumber(readUInt64LE(tail, locatorOffsetInTail + 8), `${label} ZIP64 EOCD offset`);
    const zip64Header = await fetchRange(
      url,
      archiveStart + zip64EocdOffset,
      archiveStart + zip64EocdOffset + 55,
    );
    if (zip64Header.readUInt32LE(0) !== ZIP64_EOCD) {
      throw new Error(`${label}: bad ZIP64 EOCD signature`);
    }
    centralDirectorySize = asNumber(readUInt64LE(zip64Header, 40), `${label} central directory size`);
    centralDirectoryOffset = asNumber(readUInt64LE(zip64Header, 48), `${label} central directory offset`);
  } else if (centralDirectoryOffset + centralDirectorySize > eocdOffsetInArchive) {
    throw new Error(`${label}: central directory points past EOCD`);
  }

  const centralDirectory = await fetchRange(
    url,
    archiveStart + centralDirectoryOffset,
    archiveStart + centralDirectoryOffset + centralDirectorySize - 1,
  );
  const entries = parseCentralDirectory(centralDirectory);
  return {
    centralDirectoryOffset,
    centralDirectorySize,
    eocdOffset: eocdOffsetInArchive,
    entries,
  };
}

async function localDataOffset(url, archiveStart, entry, label) {
  const localHeader = await fetchRange(
    url,
    archiveStart + entry.localHeaderOffset,
    archiveStart + entry.localHeaderOffset + 29,
  );
  const signature = localHeader.readUInt32LE(0);
  if (signature !== ZIP_LOCAL_HEADER) {
    throw new Error(`${label}: bad local header signature for ${entry.name}`);
  }
  const nameLength = localHeader.readUInt16LE(26);
  const extraLength = localHeader.readUInt16LE(28);
  return archiveStart + entry.localHeaderOffset + 30 + nameLength + extraLength;
}

function requireStored(entry, label) {
  if (entry.compressionMethod !== 0) {
    throw new Error(
      `${label}: ${entry.name} uses compression method ${entry.compressionMethod}; ` +
        "range extraction requires stored members",
    );
  }
}

function basename(path) {
  return path.split("/").pop();
}

const head = await fetchHead(factoryUrl);
const outerIndex = await readZipIndex(factoryUrl, 0, head.length, "outer factory zip");
const innerZip = outerIndex.entries.find((entry) => /\/image-[^/]+\.zip$/.test(entry.name));
if (!innerZip) {
  throw new Error("Could not find inner image-*.zip member in factory image");
}
requireStored(innerZip, "outer factory zip");

const innerZipStart = await localDataOffset(factoryUrl, 0, innerZip, "outer factory zip");
const innerIndex = await readZipIndex(
  factoryUrl,
  innerZipStart,
  innerZip.uncompressedSize,
  `inner image zip ${innerZip.name}`,
);
const bootImg = innerIndex.entries.find((entry) => entry.name === "boot.img");
if (!bootImg) {
  throw new Error(`Could not find boot.img inside ${innerZip.name}`);
}
requireStored(bootImg, `inner image zip ${innerZip.name}`);

const bootStart = await localDataOffset(factoryUrl, innerZipStart, bootImg, `inner image zip ${innerZip.name}`);
const bootEnd = bootStart + bootImg.uncompressedSize - 1;
const output = await fetchRangeToFile(factoryUrl, bootStart, bootEnd, outputPath);

console.log(`factory_url=${factoryUrl}`);
console.log(`factory_size=${head.length}`);
if (head.etag) {
  console.log(`factory_etag=${head.etag}`);
}
if (head.lastModified) {
  console.log(`factory_last_modified=${head.lastModified}`);
}
console.log(`inner_image_zip=${innerZip.name}`);
console.log(`inner_image_zip_size=${innerZip.uncompressedSize}`);
console.log(`inner_image_zip_offset=${innerZipStart}`);
console.log(`boot_img_member=${bootImg.name}`);
console.log(`boot_img_offset=${bootStart}`);
console.log(`boot_img_size=${output.bytes}`);
console.log(`boot_img_sha256=${output.sha256}`);
console.log(`output_boot_img=${outputPath}`);
console.log(`output_boot_img_basename=${basename(outputPath)}`);
