#pragma once

#include <Arduino.h>

#include "../drivers/Speaker.h"

// Falas gravadas no proprio robo: antes de achar a API ele ainda nao tem voz.
// Textos e geracao em server/tools/gerar_falas_inicio.py.
#define BOOT_CLIP(name)                                                       \
    extern const uint8_t name##_start[] asm("_binary_assets_falas_" #name "_wav_start"); \
    extern const uint8_t name##_end[] asm("_binary_assets_falas_" #name "_wav_end")

BOOT_CLIP(procurando_1);
BOOT_CLIP(procurando_2);
BOOT_CLIP(procurando_3);
BOOT_CLIP(pronto_1);
BOOT_CLIP(pronto_2);
BOOT_CLIP(pronto_3);
#undef BOOT_CLIP

struct BootClip
{
    const uint8_t* start;
    const uint8_t* end;
};

constexpr size_t BOOT_CLIP_VARIANTS = 3;
constexpr BootClip SEARCHING_CLIPS[BOOT_CLIP_VARIANTS] = {
    {procurando_1_start, procurando_1_end},
    {procurando_2_start, procurando_2_end},
    {procurando_3_start, procurando_3_end},
};
constexpr BootClip READY_CLIPS[BOOT_CLIP_VARIANTS] = {
    {pronto_1_start, pronto_1_end},
    {pronto_2_start, pronto_2_end},
    {pronto_3_start, pronto_3_end},
};

inline void playBootClip(Speaker& speaker, const BootClip (&clips)[BOOT_CLIP_VARIANTS], void (*onProgress)())
{
    constexpr size_t WAV_HEADER_BYTES = 44;
    constexpr size_t BLOCK_SAMPLES = 2048;
    const BootClip& clip = clips[esp_random() % BOOT_CLIP_VARIANTS];
    const int16_t* const samples = reinterpret_cast<const int16_t*>(clip.start + WAV_HEADER_BYTES);
    const size_t sampleCount = (clip.end - clip.start - WAV_HEADER_BYTES) / sizeof(int16_t);
    if (!speaker.beginPcmPlayback(32000, 16, 1))
        return;
    for (size_t offset = 0; offset < sampleCount; offset += BLOCK_SAMPLES)
    {
        if (!speaker.playMonoPcm(samples + offset, min(BLOCK_SAMPLES, sampleCount - offset)))
            break;
        onProgress();
    }
    speaker.stop();
}
