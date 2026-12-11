#pragma once

#include <cstdint>

#if defined(_WIN32) && defined(HOTSHOTS_COLLISION_REBUILD_BUILD)
#define HOTSHOTS_COLLISION_REBUILD_API __declspec(dllexport)
#elif defined(_WIN32)
#define HOTSHOTS_COLLISION_REBUILD_API __declspec(dllimport)
#else
#define HOTSHOTS_COLLISION_REBUILD_API
#endif

enum class HotShotsCollisionDecision : uint32_t
{
    Unsupported = 0,
    PossibleContact = 1,
    DefinitelyDisjoint = 2,
};

extern "C" HOTSHOTS_COLLISION_REBUILD_API uint32_t HotShotsCollisionAabbDecision(
    const uint8_t *rdram,
    uint32_t triangleAddress,
    uint32_t movingSphereAddress,
    uint32_t sweepEndAddress);
