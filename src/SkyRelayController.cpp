#include "SkyRelayController.hpp"

#include <iostream>
#include <cstring>


SkyRelayController::SkyRelayController(const std::string& broker,
                                       int port,
                                       const std::string& id,
                                       const std::string& topic)
    : broker_(broker),
      port_(port),
      client_id_(id),
      topic_(topic)
{
    mosquitto_lib_init();

    client_ = mosquitto_new(client_id_.c_str(), true, this);

    if (!client_) {
        std::cerr << "[SkyRelay] failed to init mqtt client\n";
        return;
    }

    mosquitto_connect_callback_set(client_, on_connected_bridge);
    mosquitto_message_callback_set(client_, on_message_bridge);
}

SkyRelayController::~SkyRelayController()
{
    if (client_) {
        mosquitto_disconnect(client_);
        mosquitto_destroy(client_);
        client_ = nullptr;
    }
    mosquitto_lib_cleanup();
}


bool SkyRelayController::attach()
{
    if (!client_) return false;

    int rc = mosquitto_connect(client_,
                               broker_.c_str(),
                               port_,
                               60);

    if (rc != MOSQ_ERR_SUCCESS) {
        std::cerr << "[SkyRelay] broker connect failed: "
                  << mosquitto_strerror(rc) << "\n";
        return false;
    }

    return true;
}

void SkyRelayController::spin()
{
    if (!client_) return;

    std::cout << "[SkyRelay] listening on topic: "
              << topic_ << "\n";

    mosquitto_loop_forever(client_, -1, 1);
}


void SkyRelayController::on_connected_bridge(struct mosquitto*,
                                            void* user,
                                            int rc)
{
    auto* self = static_cast<SkyRelayController*>(user);
    self->on_connected(rc);
}

void SkyRelayController::on_message_bridge(struct mosquitto*,
                                          void* user,
                                          const struct mosquitto_message* msg)
{
    auto* self = static_cast<SkyRelayController*>(user);
    self->on_message(msg);
}


void SkyRelayController::on_connected(int rc)
{
    if (rc != 0) {
        std::cerr << "[SkyRelay] connection error rc=" << rc << "\n";
        return;
    }

    std::cout << "[SkyRelay] connected to broker OK\n";

    mosquitto_subscribe(client_, nullptr, topic_.c_str(), 0);
    std::cout << "[SkyRelay] subscribed: " << topic_ << "\n";
}

void SkyRelayController::on_message(const struct mosquitto_message* msg)
{
    if (!msg || !msg->payload) return;

    std::string sky_state(
        static_cast<const char*>(msg->payload),
        msg->payloadlen
    );

    std::cout << "[SkyEngine] state = " << sky_state << "\n";

    interpret_sky(sky_state);
}


void SkyRelayController::interpret_sky(const std::string& state)
{
    if (state == "cloudy") {
        request_retract_panels();
    }
    else if (state == "clear") {
        request_deploy_panels();
    }
    else {
        std::cout << "[SkyEngine] unknown state ignored\n";
    }
}


void SkyRelayController::request_retract_panels()
{
    if (relay_active_) {
        std::cout << "[Relay] already ACTIVE (no action)\n";
        return;
    }

    relay_active_ = true;
    std::cout << "[Relay] >>> DEPLOY RETRACTION SIGNAL\n";
}

void SkyRelayController::request_deploy_panels()
{
    if (!relay_active_) {
        std::cout << "[Relay] already IDLE (no action)\n";
        return;
    }

    relay_active_ = false;
    std::cout << "[Relay] >>> DEPLOYMENT SIGNAL SENT\n";
}