#include "WifiManager.h"

#include <WiFi.h>

#include "config/WifiConfig.h"

void WifiManager::begin()
{
    Serial.println("[WIFI] Connecting...");
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    connectionStartedAt = millis();
}

void WifiManager::update()
{
    if (isConnected() != connected)
    {
        connected = !connected;
        connectionStartedAt = millis();
        if (connected)
            Serial.printf("[WIFI] Connected\n[WIFI] IP: %s\n", WiFi.localIP().toString().c_str());
        else
            Serial.println("[WIFI] Connection lost");
    }

    // O roteador pode demorar mais que o robo para ligar: tenta para sempre.
    if (!connected && millis() - connectionStartedAt >= CONNECTION_TIMEOUT_MS)
    {
        WiFi.disconnect();
        begin();
    }
}

bool WifiManager::isConnected() const
{
    return WiFi.status() == WL_CONNECTED;
}
