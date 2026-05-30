cmake_minimum_required(VERSION 3.20)

project(SkyRelayController LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(SkyRelayController
    src/main.cpp
    src/SkyRelayController.cpp
)

target_link_libraries(SkyRelayController PRIVATE
    mosquitto
)
