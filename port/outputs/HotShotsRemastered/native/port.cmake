if(NOT HOTSHOTS_GENERATED_DIR)
    message(FATAL_ERROR "Set HOTSHOTS_GENERATED_DIR to staged boot/overlay translations")
endif()
file(TO_CMAKE_PATH "${HOTSHOTS_GENERATED_DIR}" HOTSHOTS_GENERATED_DIR)
file(GLOB_RECURSE HOTSHOTS_SOURCES CONFIGURE_DEPENDS "${HOTSHOTS_GENERATED_DIR}/*.cpp")
set(HOTSHOTS_COMPONENT_TARGETS)
foreach(HOTSHOTS_COMPONENT onmn boot_callbacks system_init game_init menu_init movie_init offmn_init onmn_init)
    file(GLOB HOTSHOTS_COMPONENT_SOURCES CONFIGURE_DEPENDS "${HOTSHOTS_GENERATED_DIR}/${HOTSHOTS_COMPONENT}/*.cpp")
    if(NOT HOTSHOTS_COMPONENT_SOURCES)
        continue()
    endif()
    list(REMOVE_ITEM HOTSHOTS_SOURCES ${HOTSHOTS_COMPONENT_SOURCES})
    add_library(hotshots_${HOTSHOTS_COMPONENT} OBJECT ${HOTSHOTS_COMPONENT_SOURCES})
    target_link_libraries(hotshots_${HOTSHOTS_COMPONENT} PRIVATE ps2_runtime)
    target_include_directories(hotshots_${HOTSHOTS_COMPONENT} PRIVATE "${HOTSHOTS_GENERATED_DIR}/${HOTSHOTS_COMPONENT}")
    target_precompile_headers(hotshots_${HOTSHOTS_COMPONENT} PRIVATE
        "${CMAKE_SOURCE_DIR}/ps2xRuntime/include/ps2_runtime_macros.h"
        "${CMAKE_SOURCE_DIR}/ps2xRuntime/include/ps2_runtime.h")
    set_target_properties(hotshots_${HOTSHOTS_COMPONENT} PROPERTIES UNITY_BUILD ON UNITY_BUILD_BATCH_SIZE 32)
    list(APPEND HOTSHOTS_COMPONENT_TARGETS hotshots_${HOTSHOTS_COMPONENT})
    if(MSVC)
        target_compile_options(hotshots_${HOTSHOTS_COMPONENT} PRIVATE /bigobj /FS /MP2)
    endif()
endforeach()
add_executable(HotShotsRemastered
    "${CMAKE_SOURCE_DIR}/ps2xRuntime/src/main.cpp"
    ${HOTSHOTS_SOURCES}
)
target_link_libraries(HotShotsRemastered PRIVATE ps2_runtime)
add_library(hotshots_collision_override OBJECT
    "${CMAKE_CURRENT_LIST_DIR}/collision_rebuild.cpp")
target_compile_features(hotshots_collision_override PRIVATE cxx_std_20)
target_include_directories(hotshots_collision_override PRIVATE "${CMAKE_CURRENT_LIST_DIR}")
target_link_libraries(hotshots_collision_override PRIVATE ps2_runtime)
target_sources(HotShotsRemastered PRIVATE $<TARGET_OBJECTS:hotshots_collision_override>)
if(WIN32)
    # Keep iteration on high-level native algorithms out of the enormous generated-game LTCG unit.
    # The executable loads this small module at runtime; rebuilding it does not relink the game.
    add_library(hotshots_collision_rebuild_logic SHARED
        "${CMAKE_CURRENT_LIST_DIR}/collision_rebuild_math.cpp")
    target_compile_features(hotshots_collision_rebuild_logic PRIVATE cxx_std_20)
    target_compile_definitions(hotshots_collision_rebuild_logic PRIVATE HOTSHOTS_COLLISION_REBUILD_BUILD)
    target_include_directories(hotshots_collision_rebuild_logic PRIVATE "${CMAKE_CURRENT_LIST_DIR}")
    set_target_properties(hotshots_collision_rebuild_logic PROPERTIES
        OUTPUT_NAME "HotShotsCollisionRebuild"
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/$<CONFIG>"
        LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/$<CONFIG>")
    add_dependencies(HotShotsRemastered hotshots_collision_rebuild_logic)
endif()
set(HOTSHOTS_PCSX2GS_INCLUDE_DIR "" CACHE PATH "Directory containing pcsx2gs_api.h for the optional GS replay and live DX11 probe")
if(WIN32 AND PS2X_ENABLE_OPENGL_GS AND HOTSHOTS_PCSX2GS_INCLUDE_DIR)
    add_executable(hotshots_gs_replay EXCLUDE_FROM_ALL "${CMAKE_CURRENT_LIST_DIR}/gs_replay.cpp")
    target_include_directories(hotshots_gs_replay PRIVATE "${HOTSHOTS_PCSX2GS_INCLUDE_DIR}")
    target_link_libraries(hotshots_gs_replay PRIVATE ps2_runtime user32)
endif()
if(WIN32 AND HOTSHOTS_PCSX2GS_INCLUDE_DIR)
    set(dx11_source "${CMAKE_CURRENT_LIST_DIR}/dx11_live.cpp")
    set(win32_frontend_source "${CMAKE_CURRENT_LIST_DIR}/win32_frontend.cpp")
    target_sources(ps2_runtime PRIVATE "${dx11_source}" "${win32_frontend_source}")
    set_property(SOURCE "${dx11_source}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
        INCLUDE_DIRECTORIES "${HOTSHOTS_PCSX2GS_INCLUDE_DIR}")
    foreach(source ps2_runtime.cpp ps2_pad.cpp Kernel/Stubs/Pad.cpp)
        set(path "${CMAKE_SOURCE_DIR}/ps2xRuntime/src/lib/${source}")
        set_property(SOURCE "${path}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
            INCLUDE_DIRECTORIES "${CMAKE_CURRENT_LIST_DIR}")
        set_property(SOURCE "${path}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
            COMPILE_DEFINITIONS HOTSHOTS_NATIVE_FRONTEND)
    endforeach()
endif()
foreach(source ps2_runtime.cpp Kernel/EeScheduler.cpp gs/gs_frontend.cpp)
    set(path "${CMAKE_SOURCE_DIR}/ps2xRuntime/src/lib/${source}")
    set_property(SOURCE "${path}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
        INCLUDE_DIRECTORIES "${CMAKE_CURRENT_LIST_DIR}")
    set_property(SOURCE "${path}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
        COMPILE_DEFINITIONS HOTSHOTS_GS_TRACE)
    if(WIN32 AND HOTSHOTS_PCSX2GS_INCLUDE_DIR)
        set_property(SOURCE "${path}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
            COMPILE_DEFINITIONS HOTSHOTS_DX11_LIVE)
        set_property(SOURCE "${path}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
            INCLUDE_DIRECTORIES "${HOTSHOTS_PCSX2GS_INCLUDE_DIR}")
    endif()
endforeach()
set(HOTSHOTS_KZVU_LIBRARY "" CACHE FILEPATH "Optional prebuilt microVU library")
set(HOTSHOTS_KZVU_INCLUDE_DIR "" CACHE PATH "Directory containing kzvu.h")
if(HOTSHOTS_KZVU_LIBRARY OR HOTSHOTS_KZVU_INCLUDE_DIR)
    if(NOT MSVC OR NOT EXISTS "${HOTSHOTS_KZVU_LIBRARY}" OR NOT EXISTS "${HOTSHOTS_KZVU_INCLUDE_DIR}/kzvu.h")
        message(FATAL_ERROR "microVU requires the MSVC kzvu library and its corresponding kzvu.h")
    endif()
    file(SHA256 "${HOTSHOTS_KZVU_LIBRARY}" HOTSHOTS_KZVU_SHA)
    foreach(source ps2_memory.cpp ps2_runtime.cpp)
        set(path "${CMAKE_SOURCE_DIR}/ps2xRuntime/src/lib/${source}")
        set_property(SOURCE "${path}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
            COMPILE_DEFINITIONS HOTSHOTS_KZVU "HOTSHOTS_KZVU_SHA=\"${HOTSHOTS_KZVU_SHA}\"")
        set_property(SOURCE "${path}" TARGET_DIRECTORY ps2_runtime APPEND PROPERTY
            INCLUDE_DIRECTORIES "${HOTSHOTS_KZVU_INCLUDE_DIR}")
    endforeach()
    target_link_libraries(ps2_runtime PRIVATE "${HOTSHOTS_KZVU_LIBRARY}" pathcch.lib)
endif()
foreach(HOTSHOTS_COMPONENT onmn boot_callbacks system_init game_init menu_init movie_init offmn_init onmn_init)
    if(TARGET hotshots_${HOTSHOTS_COMPONENT})
        target_sources(HotShotsRemastered PRIVATE $<TARGET_OBJECTS:hotshots_${HOTSHOTS_COMPONENT}>)
    endif()
endforeach()
target_include_directories(HotShotsRemastered PRIVATE "${HOTSHOTS_GENERATED_DIR}")
target_precompile_headers(HotShotsRemastered PRIVATE
    "${CMAKE_SOURCE_DIR}/ps2xRuntime/include/ps2_runtime_macros.h"
    "${CMAKE_SOURCE_DIR}/ps2xRuntime/include/ps2_runtime.h"
    "${HOTSHOTS_GENERATED_DIR}/ps2_recompiled_functions.h"
)
set_target_properties(HotShotsRemastered PROPERTIES UNITY_BUILD ON UNITY_BUILD_BATCH_SIZE 32)
if(MSVC)
    target_compile_options(HotShotsRemastered PRIVATE /bigobj /FS /MP2)
    target_link_options(HotShotsRemastered PRIVATE /DEBUG /MAP)
endif()

# Ahead-of-time translated VU1 microprograms. Run the game with HOTSHOTS_VU_AOT_EMIT=<this folder>
# to write one vu1_aot_<hash>.cpp per microprogram image it meets, then build again.
# HOTSHOTS_VU_AOT=check compares every translated run with the interpreter; =0 turns them off.
add_executable(hotshots_vu_replay EXCLUDE_FROM_ALL "${CMAKE_CURRENT_LIST_DIR}/vu_replay.cpp")
target_link_libraries(hotshots_vu_replay PRIVATE ps2_runtime)
set(HOTSHOTS_VU_AOT_DIR "" CACHE PATH "Folder of generated vu1_aot_*.cpp files (empty: none)")
if(HOTSHOTS_VU_AOT_DIR)
    file(TO_CMAKE_PATH "${HOTSHOTS_VU_AOT_DIR}" HOTSHOTS_VU_AOT_DIR)
    file(GLOB HOTSHOTS_VU_AOT_SOURCES CONFIGURE_DEPENDS "${HOTSHOTS_VU_AOT_DIR}/vu1_aot_*.cpp" "${HOTSHOTS_VU_AOT_DIR}/vu0_aot_*.cpp")
    if(HOTSHOTS_VU_AOT_SOURCES)
        add_library(hotshots_vu1_aot OBJECT ${HOTSHOTS_VU_AOT_SOURCES})
        target_link_libraries(hotshots_vu1_aot PRIVATE ps2_runtime)
        if(MSVC)
            target_compile_options(hotshots_vu1_aot PRIVATE /bigobj /FS /MP2 /O2)
        endif()
        target_sources(HotShotsRemastered PRIVATE $<TARGET_OBJECTS:hotshots_vu1_aot>)
        target_sources(hotshots_vu_replay PRIVATE $<TARGET_OBJECTS:hotshots_vu1_aot>)
    endif()
endif()

# Ahead-of-time translated IOP modules. Run the game with HOTSHOTS_IOP_AOT_EMIT=<this folder> to
# write one iop_aot_<hash>.cpp per loaded module, then build again. HOTSHOTS_IOP_AOT=0 turns them off.
set(HOTSHOTS_IOP_AOT_DIR "" CACHE PATH "Folder of generated iop_aot_*.cpp files (empty: none)")
if(HOTSHOTS_IOP_AOT_DIR)
    file(TO_CMAKE_PATH "${HOTSHOTS_IOP_AOT_DIR}" HOTSHOTS_IOP_AOT_DIR)
    file(GLOB HOTSHOTS_IOP_AOT_SOURCES CONFIGURE_DEPENDS "${HOTSHOTS_IOP_AOT_DIR}/iop_aot_*.cpp")
    if(HOTSHOTS_IOP_AOT_SOURCES)
        get_target_property(HOTSHOTS_IOP_SOURCE_DIR ps2_iop SOURCE_DIR)
        add_library(hotshots_iop_aot OBJECT ${HOTSHOTS_IOP_AOT_SOURCES})
        target_link_libraries(hotshots_iop_aot PRIVATE ps2_iop)
        target_include_directories(hotshots_iop_aot PRIVATE "${HOTSHOTS_IOP_SOURCE_DIR}/src/emulator/core")
        if(MSVC)
            target_compile_options(hotshots_iop_aot PRIVATE /bigobj /FS /MP2 /O2)
        endif()
        target_sources(HotShotsRemastered PRIVATE $<TARGET_OBJECTS:hotshots_iop_aot>)
    endif()
endif()

# Profile-guided optimisation. INSTRUMENT/OPTIMIZE use exact MSVC counters;
# SPGO/SPGO_OPTIMIZE use sampled CPU profiles without slowing down the game.
# Keep translated game code in the LTCG unit as well as the runtime.
set(HOTSHOTS_PGO "OFF" CACHE STRING "Runtime optimisation: OFF, LTCG, INSTRUMENT, OPTIMIZE, SPGO or SPGO_OPTIMIZE")
set_property(CACHE HOTSHOTS_PGO PROPERTY STRINGS OFF LTCG INSTRUMENT OPTIMIZE SPGO SPGO_OPTIMIZE)
set(HOTSHOTS_PGO_SPD "" CACHE FILEPATH "Populated sample profile database used by SPGO_OPTIMIZE")
if(MSVC AND NOT HOTSHOTS_PGO STREQUAL "OFF")
    target_compile_options(ps2_runtime PRIVATE $<$<CONFIG:Release>:/GL>)
    target_compile_options(HotShotsRemastered PRIVATE $<$<CONFIG:Release>:/GL>)
    foreach(HOTSHOTS_COMPONENT_TARGET IN LISTS HOTSHOTS_COMPONENT_TARGETS)
        target_compile_options(${HOTSHOTS_COMPONENT_TARGET} PRIVATE $<$<CONFIG:Release>:/GL>)
    endforeach()
    set_property(TARGET ps2_runtime APPEND PROPERTY STATIC_LIBRARY_OPTIONS $<$<CONFIG:Release>:/LTCG>)
    target_link_options(HotShotsRemastered PRIVATE $<$<CONFIG:Release>:/LTCG>)
    if(HOTSHOTS_PGO STREQUAL "INSTRUMENT")
        target_link_options(HotShotsRemastered PRIVATE $<$<CONFIG:Release>:/GENPROFILE>)
    elseif(HOTSHOTS_PGO STREQUAL "OPTIMIZE")
        target_link_options(HotShotsRemastered PRIVATE $<$<CONFIG:Release>:/USEPROFILE>)
    elseif(HOTSHOTS_PGO STREQUAL "SPGO")
        target_link_options(HotShotsRemastered PRIVATE $<$<CONFIG:Release>:/SPGO>)
    elseif(HOTSHOTS_PGO STREQUAL "SPGO_OPTIMIZE")
        if(NOT HOTSHOTS_PGO_SPD OR NOT EXISTS "${HOTSHOTS_PGO_SPD}" OR IS_DIRECTORY "${HOTSHOTS_PGO_SPD}")
            message(FATAL_ERROR "HOTSHOTS_PGO=SPGO_OPTIMIZE requires HOTSHOTS_PGO_SPD to name a populated .spd file")
        endif()
        target_link_options(HotShotsRemastered PRIVATE
            $<$<CONFIG:Release>:/SPGO>
            "$<$<CONFIG:Release>:/SPDIN:${HOTSHOTS_PGO_SPD}>")
    elseif(NOT HOTSHOTS_PGO STREQUAL "LTCG")
        message(FATAL_ERROR "HOTSHOTS_PGO must be OFF, LTCG, INSTRUMENT, OPTIMIZE, SPGO or SPGO_OPTIMIZE")
    endif()
endif()

ps2x_stage_ffmpeg_runtime_dlls(HotShotsRemastered)
set(HOTSHOTS_RENDERDOC_INCLUDE_DIR "" CACHE PATH "Directory containing the optional RenderDoc application API header")
if(WIN32 AND PS2X_ENABLE_OPENGL_GS AND HOTSHOTS_RENDERDOC_INCLUDE_DIR)
    if(NOT EXISTS "${HOTSHOTS_RENDERDOC_INCLUDE_DIR}/renderdoc_app.h")
        message(FATAL_ERROR "HOTSHOTS_RENDERDOC_INCLUDE_DIR must contain renderdoc_app.h")
    endif()
    target_include_directories(ps2_runtime PRIVATE "${HOTSHOTS_RENDERDOC_INCLUDE_DIR}")
    target_compile_definitions(ps2_runtime PRIVATE HOTSHOTS_RENDERDOC_CAPTURE=1)
endif()
if(WIN32 AND PS2X_ENABLE_OPENGL_GS)
    add_executable(hotshots_gs_gpu_probe "${CMAKE_CURRENT_LIST_DIR}/gs_gpu_probe.cpp")
    target_link_libraries(hotshots_gs_gpu_probe PRIVATE ps2_runtime)
endif()
