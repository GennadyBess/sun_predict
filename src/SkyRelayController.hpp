#pragma once

#include <string>
#include <mosquitto.h>


class SkyRelayController {
public:
    SkyRelayController(const std::string& broker,
                       int port,
                       const std::string& client_id,
                       const std::string& topic);

    ~SkyRelayController();

    bool attach();

    void spin();

private:
    static void on_connected_bridge(struct mosquitto*,
                                   void* userdata,
                                   int rc);

    static void on_message_bridge(struct mosquitto*,
                                 void* userdata,
                                 const struct mosquitto_message* msg);

    void on_connected(int rc);
    void on_message(const struct mosquitto_message* msg);

    void interpret_sky(const std::string& state);

    void request_retract_panels();
    void request_deploy_panels();

private:
    std::string broker_;
    int port_;
    std::string client_id_;
    std::string topic_;

    struct mosquitto* client_ = nullptr;

    bool relay_active_ = false;
};