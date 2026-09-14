/*
 * Prepare one bounded chunk of the Maple Leaf Rag for the proven N-SILVER
 * direct PCM route.
 *
 * The source recording is 48 kHz, stereo, signed 16-bit PCM.  The Qualcomm
 * direct backend that reached the N-SILVER speaker amplifier accepts 48 kHz,
 * stereo, signed 32-bit PCM.  Each invocation advances a persistent frame
 * cursor and replaces /expose-sine-attended.wav with the full recording.  The
 * paired, SHA-pinned expose-tool patch raises its bounded player timeout from
 * eight to 190 seconds so the route stays open continuously.  A conservative
 * 1/16 digital scale (-24.08 dB) and 20 ms start/end fades keep the direct
 * amplifier path away from full-scale transients and suppress edge clicks.
 * Runtime conversion avoids embedding a roughly 65 MiB S32 copy in the boot
 * image.
 *
 * @ref LLP 0157#11-sound — audible output must exercise a real physical sink.
 */

#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <unistd.h>

#define DEFAULT_SOURCE_PATH "/maple-leaf-rag-live.wav"
#define DEFAULT_OUTPUT_PATH "/expose-sine-attended.wav"
#define DEFAULT_STATE_PATH "/tmp/expose-maple-frame-offset"
#define DEFAULT_CHUNK_FRAMES UINT64_C(8099492)
#define OUTPUT_SCALE 4096
#define FADE_FRAMES UINT64_C(960)

struct wav_info {
  uint64_t data_offset;
  uint64_t data_bytes;
  uint16_t format;
  uint16_t channels;
  uint32_t sample_rate;
  uint16_t block_align;
  uint16_t bits_per_sample;
};

static uint16_t read_le16(const unsigned char *bytes) {
  return (uint16_t)((uint16_t)bytes[0] | ((uint16_t)bytes[1] << 8));
}

static uint32_t read_le32(const unsigned char *bytes) {
  return (uint32_t)bytes[0] | ((uint32_t)bytes[1] << 8) |
         ((uint32_t)bytes[2] << 16) | ((uint32_t)bytes[3] << 24);
}

static void write_le16(unsigned char *bytes, uint16_t value) {
  bytes[0] = (unsigned char)(value & 0xffu);
  bytes[1] = (unsigned char)((value >> 8) & 0xffu);
}

static void write_le32(unsigned char *bytes, uint32_t value) {
  bytes[0] = (unsigned char)(value & 0xffu);
  bytes[1] = (unsigned char)((value >> 8) & 0xffu);
  bytes[2] = (unsigned char)((value >> 16) & 0xffu);
  bytes[3] = (unsigned char)((value >> 24) & 0xffu);
}

static int skip_bytes(FILE *file, uint64_t count) {
  if (count > (uint64_t)INT64_MAX) {
    errno = EOVERFLOW;
    return -1;
  }
  return fseeko(file, (off_t)count, SEEK_CUR);
}

static int inspect_wav(FILE *file, struct wav_info *info) {
  unsigned char header[12];
  int saw_format = 0;

  memset(info, 0, sizeof(*info));
  if (fread(header, 1, sizeof(header), file) != sizeof(header) ||
      memcmp(header, "RIFF", 4) != 0 || memcmp(header + 8, "WAVE", 4) != 0) {
    fprintf(stderr, "maple-convert: source is not a RIFF/WAVE file\n");
    return -1;
  }

  for (;;) {
    unsigned char chunk_header[8];
    uint32_t chunk_bytes;
    off_t payload_offset;

    if (fread(chunk_header, 1, sizeof(chunk_header), file) !=
        sizeof(chunk_header)) {
      fprintf(stderr, "maple-convert: source has no usable data chunk\n");
      return -1;
    }
    chunk_bytes = read_le32(chunk_header + 4);
    payload_offset = ftello(file);
    if (payload_offset < 0) {
      perror("maple-convert: ftello");
      return -1;
    }

    if (memcmp(chunk_header, "fmt ", 4) == 0) {
      unsigned char format[16];
      if (chunk_bytes < sizeof(format) ||
          fread(format, 1, sizeof(format), file) != sizeof(format)) {
        fprintf(stderr, "maple-convert: malformed fmt chunk\n");
        return -1;
      }
      info->format = read_le16(format);
      info->channels = read_le16(format + 2);
      info->sample_rate = read_le32(format + 4);
      info->block_align = read_le16(format + 12);
      info->bits_per_sample = read_le16(format + 14);
      saw_format = 1;
      if (skip_bytes(file, (uint64_t)chunk_bytes - sizeof(format)) != 0) {
        perror("maple-convert: skip fmt extension");
        return -1;
      }
    } else if (memcmp(chunk_header, "data", 4) == 0) {
      if (!saw_format) {
        fprintf(stderr, "maple-convert: data chunk precedes fmt chunk\n");
        return -1;
      }
      info->data_offset = (uint64_t)payload_offset;
      info->data_bytes = chunk_bytes;
      return 0;
    } else if (skip_bytes(file, chunk_bytes) != 0) {
      perror("maple-convert: skip chunk");
      return -1;
    }

    if ((chunk_bytes & 1u) != 0 && skip_bytes(file, 1) != 0) {
      perror("maple-convert: skip chunk padding");
      return -1;
    }
  }
}

static int read_cursor(const char *path, uint64_t *cursor) {
  FILE *state = fopen(path, "r");
  unsigned long long parsed;

  if (state == NULL) {
    if (errno == ENOENT) {
      *cursor = 0;
      return 0;
    }
    perror("maple-convert: open state");
    return -1;
  }
  if (fscanf(state, "%llu", &parsed) != 1) {
    fprintf(stderr, "maple-convert: malformed state file %s\n", path);
    fclose(state);
    return -1;
  }
  if (fclose(state) != 0) {
    perror("maple-convert: close state");
    return -1;
  }
  *cursor = (uint64_t)parsed;
  return 0;
}

static int write_cursor(const char *path, uint64_t cursor,
                        uint64_t total_frames) {
  FILE *state = fopen(path, "w");
  if (state == NULL) {
    perror("maple-convert: create state");
    return -1;
  }
  if (fprintf(state, "%llu %llu\n", (unsigned long long)cursor,
              (unsigned long long)total_frames) < 0 || fflush(state) != 0 ||
      fsync(fileno(state)) != 0 || fclose(state) != 0) {
    perror("maple-convert: write state");
    return -1;
  }
  return 0;
}

static int write_output_header(FILE *output, uint64_t frames) {
  unsigned char header[44];
  uint64_t data_bytes_64 = frames * UINT64_C(8);
  uint32_t data_bytes;

  if (data_bytes_64 > UINT32_MAX - 36u) {
    fprintf(stderr, "maple-convert: output chunk is too large for RIFF\n");
    return -1;
  }
  data_bytes = (uint32_t)data_bytes_64;
  memset(header, 0, sizeof(header));
  memcpy(header, "RIFF", 4);
  write_le32(header + 4, data_bytes + 36u);
  memcpy(header + 8, "WAVEfmt ", 8);
  write_le32(header + 16, 16u);
  write_le16(header + 20, 1u);
  write_le16(header + 22, 2u);
  write_le32(header + 24, 48000u);
  write_le32(header + 28, 48000u * 8u);
  write_le16(header + 32, 8u);
  write_le16(header + 34, 32u);
  memcpy(header + 36, "data", 4);
  write_le32(header + 40, data_bytes);
  if (fwrite(header, 1, sizeof(header), output) != sizeof(header)) {
    perror("maple-convert: write output header");
    return -1;
  }
  return 0;
}

static int convert_chunk(FILE *source, FILE *output, uint64_t frames) {
  unsigned char input[4096 * 4];
  unsigned char converted[4096 * 8];
  uint64_t remaining = frames;
  uint64_t converted_frames = 0;

  while (remaining != 0) {
    size_t frame_count = remaining > 4096 ? 4096 : (size_t)remaining;
    size_t input_bytes = frame_count * 4;
    size_t frame;

    if (fread(input, 1, input_bytes, source) != input_bytes) {
      fprintf(stderr, "maple-convert: unexpected end of PCM data\n");
      return -1;
    }
    for (frame = 0; frame < frame_count; ++frame) {
      uint64_t position = converted_frames + frame;
      uint64_t end_distance = frames - position - 1;
      uint64_t fade_numerator = FADE_FRAMES;
      size_t channel;

      if (position < fade_numerator) {
        fade_numerator = position;
      }
      if (end_distance < fade_numerator) {
        fade_numerator = end_distance;
      }
      for (channel = 0; channel < 2; ++channel) {
        size_t sample = frame * 2 + channel;
        int16_t s16 = (int16_t)read_le16(input + sample * 2);
        int64_t scaled = (int64_t)s16 * OUTPUT_SCALE *
                         (int64_t)fade_numerator / (int64_t)FADE_FRAMES;
        write_le32(converted + sample * 4, (uint32_t)(int32_t)scaled);
      }
    }
    if (fwrite(converted, 1, frame_count * 8, output) != frame_count * 8) {
      perror("maple-convert: write PCM data");
      return -1;
    }
    remaining -= frame_count;
    converted_frames += frame_count;
  }
  return 0;
}

int main(int argc, char **argv) {
  const char *source_path = DEFAULT_SOURCE_PATH;
  const char *output_path = DEFAULT_OUTPUT_PATH;
  const char *state_path = DEFAULT_STATE_PATH;
  uint64_t chunk_frames = DEFAULT_CHUNK_FRAMES;
  struct wav_info wav;
  uint64_t cursor;
  uint64_t total_frames;
  uint64_t frames;
  FILE *source = NULL;
  FILE *output = NULL;
  int result = 1;

  /* The explicit mode is for host-side verification.  Normal tinyplay-style
   * arguments are intentionally ignored by the initramfs helper. */
  if (argc > 1 && strcmp(argv[1], "--convert") == 0) {
    char *end = NULL;
    unsigned long long parsed;
    if (argc != 6) {
      fprintf(stderr,
              "usage: %s --convert SOURCE OUTPUT STATE CHUNK_FRAMES\n",
              argv[0]);
      return 2;
    }
    source_path = argv[2];
    output_path = argv[3];
    state_path = argv[4];
    errno = 0;
    parsed = strtoull(argv[5], &end, 10);
    if (errno != 0 || end == argv[5] || *end != '\0' || parsed == 0) {
      fprintf(stderr, "maple-convert: invalid chunk frame count %s\n", argv[5]);
      return 2;
    }
    chunk_frames = (uint64_t)parsed;
  }

  source = fopen(source_path, "rb");
  if (source == NULL) {
    perror("maple-convert: open source");
    goto done;
  }
  if (inspect_wav(source, &wav) != 0) {
    goto done;
  }
  if (wav.format != 1 || wav.channels != 2 || wav.sample_rate != 48000 ||
      wav.block_align != 4 || wav.bits_per_sample != 16 ||
      (wav.data_bytes % wav.block_align) != 0) {
    fprintf(stderr,
            "maple-convert: expected PCM S16_LE stereo 48000 Hz; got "
            "format=%u channels=%u rate=%u align=%u bits=%u bytes=%llu\n",
            wav.format, wav.channels, wav.sample_rate, wav.block_align,
            wav.bits_per_sample, (unsigned long long)wav.data_bytes);
    goto done;
  }
  total_frames = wav.data_bytes / wav.block_align;
  if (read_cursor(state_path, &cursor) != 0) {
    goto done;
  }
  if (cursor >= total_frames) {
    fprintf(stderr, "maple-convert: cursor %llu reached total %llu frames\n",
            (unsigned long long)cursor, (unsigned long long)total_frames);
    goto done;
  }
  frames = total_frames - cursor;
  if (frames > chunk_frames) {
    frames = chunk_frames;
  }
  if (wav.data_offset + cursor * wav.block_align > (uint64_t)INT64_MAX ||
      fseeko(source, (off_t)(wav.data_offset + cursor * wav.block_align),
             SEEK_SET) != 0) {
    perror("maple-convert: seek PCM data");
    goto done;
  }

  output = fopen(output_path, "wb");
  if (output == NULL) {
    perror("maple-convert: create output");
    goto done;
  }
  if (write_output_header(output, frames) != 0 ||
      convert_chunk(source, output, frames) != 0 || fflush(output) != 0 ||
      fsync(fileno(output)) != 0 || fclose(output) != 0) {
    output = NULL;
    perror("maple-convert: finalize output");
    goto done;
  }
  output = NULL;
  if (write_cursor(state_path, cursor + frames, total_frames) != 0) {
    goto done;
  }
  printf("maple-convert: chunk=%llu start_frame=%llu frames=%llu "
         "next_frame=%llu total_frames=%llu duration_ms=%llu "
         "scale=1/16 fade_frames=%llu\n",
         (unsigned long long)(cursor / chunk_frames + 1),
         (unsigned long long)cursor, (unsigned long long)frames,
         (unsigned long long)(cursor + frames),
         (unsigned long long)total_frames,
         (unsigned long long)(frames * 1000u / wav.sample_rate),
         (unsigned long long)FADE_FRAMES);
  result = 0;

done:
  if (output != NULL) {
    fclose(output);
  }
  if (source != NULL) {
    fclose(source);
  }
  return result;
}
