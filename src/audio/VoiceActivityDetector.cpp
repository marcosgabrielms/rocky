#include "VoiceActivityDetector.h"

void VoiceActivityDetector::begin()
{
    level = 0.0F;
    stateStartedAt = millis();
    state = State::Silence;
    speechStarted = false;
    speechEnded = false;
}

bool VoiceActivityDetector::update(float rms, uint32_t releaseTimeMs)
{
    level = rms;
    const uint32_t now = millis();
    speechStarted = false;
    speechEnded = false;

    switch (state)
    {
    case State::Silence:
        if (level < THRESHOLD_ON)
            break;

        state = State::SpeechStarting;
        stateStartedAt = now;
        break;

    case State::SpeechStarting:
        if (level < THRESHOLD_ON)
        {
            state = State::Silence;
            break;
        }

        if (now - stateStartedAt >= ATTACK_TIME_MS)
        {
            state = State::Speaking;
            speechStarted = true;
        }
        break;

    case State::Speaking:
        if (level > THRESHOLD_OFF)
            break;

        state = State::SpeechEnding;
        stateStartedAt = now;
        break;

    case State::SpeechEnding:
        if (level > THRESHOLD_OFF)
        {
            state = State::Speaking;
            break;
        }

        if (now - stateStartedAt >= releaseTimeMs)
        {
            state = State::Silence;
            speechEnded = true;
        }
        break;
    }

    return isSpeaking();
}

bool VoiceActivityDetector::isSpeaking() const
{
    return state == State::Speaking || state == State::SpeechEnding;
}

bool VoiceActivityDetector::isStartingSpeech() const
{
    return state == State::SpeechStarting;
}

bool VoiceActivityDetector::didSpeechStart()
{
    const bool event = speechStarted;
    speechStarted = false;
    return event;
}

bool VoiceActivityDetector::didSpeechEnd()
{
    const bool event = speechEnded;
    speechEnded = false;
    return event;
}

float VoiceActivityDetector::getLevel() const
{
    return level;
}

const char* VoiceActivityDetector::getStateName() const
{
    switch (state)
    {
    case State::Silence:
        return "SILENCE";
    case State::SpeechStarting:
        return "SPEECH_STARTING";
    case State::Speaking:
        return "SPEECH";
    case State::SpeechEnding:
        return "SPEECH_ENDING";
    }

    return "UNKNOWN";
}

uint32_t VoiceActivityDetector::getReleaseElapsedMs() const
{
    return state == State::SpeechEnding ? millis() - stateStartedAt : 0;
}
