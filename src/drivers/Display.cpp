#include "Display.h"

Display::Display()
    : oled(WIDTH, HEIGHT, &Wire, -1)
{
}

bool Display::begin()
{
    Wire.begin(SDA_PIN, SCL_PIN);

    if (!oled.begin(SSD1306_SWITCHCAPVCC, I2C_ADDRESS))
        return false;

    oled.clearDisplay();
    oled.display();

    return xTaskCreatePinnedToCore(sendFrames, "display", 4096, this, 1, &sendTask, 0) == pdPASS;
}

void Display::clear()
{
    // O quadro em envio usa o mesmo buffer; desenhar por cima dele causaria cintilacao.
    while (busy)
        vTaskDelay(1);
    oled.clearDisplay();
}

void Display::show()
{
    busy = true;
    xTaskNotifyGive(sendTask);
}

bool Display::isBusy() const
{
    return busy;
}

void Display::sendFrames(void* context)
{
    Display& self = *static_cast<Display*>(context);
    while (true)
    {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
        self.oled.display();
        self.busy = false;
    }
}

void Display::fillRoundRect(int16_t x,
                            int16_t y,
                            int16_t width,
                            int16_t height,
                            int16_t radius)
{
    oled.fillRoundRect(x, y, width, height, radius, SSD1306_WHITE);
}

void Display::drawLine(int16_t x1, int16_t y1, int16_t x2, int16_t y2)
{
    oled.drawLine(x1, y1, x2, y2, SSD1306_WHITE);
}

void Display::showConnecting(const char* line1, const char* line2, uint8_t dots)
{
    clear();
    oled.cp437(true);
    oled.setTextColor(SSD1306_WHITE);
    oled.setTextSize(1);
    // Cada caractere da fonte padrao ocupa 6 pixels.
    oled.setCursor((WIDTH - strlen(line1) * 6) / 2, 14);
    oled.print(line1);
    oled.setCursor((WIDTH - strlen(line2) * 6) / 2, 28);
    oled.print(line2);
    for (uint8_t dot = 0; dot < dots; ++dot)
        oled.fillCircle(WIDTH / 2 - 12 + dot * 12, 50, 3, SSD1306_WHITE);
    show();
}
