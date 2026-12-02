if(NOT HOTSHOTS_GENERATED_DIR)
    message(FATAL_ERROR "Set HOTSHOTS_GENERATED_DIR to staged boot/overlay translations")
endif()
file(TO_CMAKE_PATH "${HOTSHOTS_GENERATED_DIR}" HOTSHOTS_GENERATED_DIR)
file(GLOB_RECURSE HOTSHOTS_SOURCES CONFIGURE_DEPENDS "${HOTSHOTS_GENERATED_DIR}/*.cpp")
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
    if(MSVC)
        target_compile_options(hotshots_${HOTSHOTS_COMPONENT} PRIVATE /bigobj /FS /MP2 /O1)
    endif()
endforeach()
add_executable(HotShotsRemastered
    "${CMAKE_SOURCE_DIR}/ps2xRuntime/src/main.cpp"
    ${HOTSHOTS_SOURCES}
)
target_link_libraries(HotShotsRemastered PRIVATE ps2_runtime)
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
    target_compile_options(HotShotsRemastered PRIVATE /bigobj /FS /MP2 /O1)
    target_link_options(HotShotsRemastered PRIVATE /DEBUG /MAP)
endif()

# Ahead-of-time translated VU1 microprograms. Run the game with HOTSHOTS_VU_AOT_EMIT=<this folder>
# to write one vu1_aot_<hash>.cpp per microprogram image it meets, then build again.
# HOTSHOTS_VU_AOT=check compares every translated run with the interpreter; =0 turns them off.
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

# Profile-guided optimisation of the runtime library (the VU interpreter dominates 3D screens).
# INSTRUMENT: build, play, then collect counts with pgosweep. OPTIMIZE: relink using them.
# Only ps2_runtime is compiled with /GL, so the generated game code is not rebuilt.
set(HOTSHOTS_PGO "OFF" CACHE STRING "Runtime profile-guided optimisation: OFF, INSTRUMENT or OPTIMIZE")
set_property(CACHE HOTSHOTS_PGO PROPERTY STRINGS OFF INSTRUMENT OPTIMIZE)
if(MSVC AND NOT HOTSHOTS_PGO STREQUAL "OFF")
    target_compile_options(ps2_runtime PRIVATE $<$<CONFIG:Release>:/GL>)
    set_property(TARGET ps2_runtime APPEND PROPERTY STATIC_LIBRARY_OPTIONS $<$<CONFIG:Release>:/LTCG>)
    if(HOTSHOTS_PGO STREQUAL "INSTRUMENT")
        target_link_options(HotShotsRemastered PRIVATE $<$<CONFIG:Release>:/LTCG:PGINSTRUMENT>)
    elseif(HOTSHOTS_PGO STREQUAL "OPTIMIZE")
        target_link_options(HotShotsRemastered PRIVATE $<$<CONFIG:Release>:/LTCG:PGOPTIMIZE>)
    else()
        message(FATAL_ERROR "HOTSHOTS_PGO must be OFF, INSTRUMENT or OPTIMIZE")
    endif()
endif()

ps2x_stage_ffmpeg_runtime_dlls(HotShotsRemastered)
if(WIN32 AND PS2X_ENABLE_OPENGL_GS)
    add_executable(hotshots_gs_gpu_probe "${CMAKE_CURRENT_LIST_DIR}/gs_gpu_probe.cpp")
    target_link_libraries(hotshots_gs_gpu_probe PRIVATE ps2_runtime)
endif()
