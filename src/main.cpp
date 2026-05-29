#include "SkyRelayController.hpp"

#include <iostream>

int main() {
    // Адрес локального брокера mosquitto и наш клиент
    SkyRelayController motor(
        /*host=*/      "localhost",
        /*port=*/      1883,
        /*client_id=*/ "solar_motor_client",
        /*topic=*/     "sky/state"
    );

    if (!motor.attach()) {
        std::cerr << "Failed to connect to broker. Is mosquitto running?" << std::endl;
        return 1;
    }
    
    motor.spin();
    return 0;
}