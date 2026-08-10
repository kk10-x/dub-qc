cmake_minimum_required(VERSION 3.16)
project(scte35_qc LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

add_compile_options(-Wall -Wextra)

add_executable(scte35-qc
  src/main.cpp
  src/ts.cpp
  src/scte35.cpp
)
target_include_directories(scte35-qc PRIVATE src)

install(TARGETS scte35-qc RUNTIME DESTINATION bin)
