#pragma once

#include <Arduino.h>
#include <Wire.h>

#include <atomic>

#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

class Display
{
public:

    Display();

    bool begin();

    void clear();

    // Envia o quadro em segundo plano: o I2C leva ~25 ms e faria o loop perder audio do microfone.
    void show();
    bool isBusy() const;

    void fillRoundRect(int16_t x,
                       int16_t y,
                       int16_t width,
                       int16_t height,
                       int16_t radius);

    void drawLine(int16_t x1, int16_t y1, int16_t x2, int16_t y2);

    void showAttentionPrompt(uint32_t secondsRemaining);

    void showTime(const String& time);

    void showConnecting(const char* line1, const char* line2, uint8_t dots);

private:

    static constexpr uint8_t WIDTH = 128;
    static constexpr uint8_t HEIGHT = 64;
    static constexpr uint8_t SDA_PIN = 8;
    static constexpr uint8_t SCL_PIN = 9;
    static constexpr uint8_t I2C_ADDRESS = 0x3C;

    Adafruit_SSD1306 oled;
    TaskHandle_t sendTask = nullptr;
    std::atomic<bool> busy{false};

    static void sendFrames(void* context);
};
