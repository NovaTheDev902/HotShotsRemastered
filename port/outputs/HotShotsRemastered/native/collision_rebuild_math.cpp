#include "collision_rebuild_math.h"

#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string_view>

namespace
{
    constexpr uint32_t kRdramSize = 0x02000000u;

    bool isOrdinaryRdramRange(uint32_t address, uint32_t size)
    {
        return address < kRdramSize && size <= kRdramSize - address;
    }

    float readFloat(const uint8_t *rdram, uint32_t address)
    {
        uint32_t bits = 0u;
        std::memcpy(&bits, rdram + address, sizeof(bits));
        return std::bit_cast<float>(bits);
    }

    HotShotsCollisionDecision decide(const uint8_t *rdram,
                                     uint32_t triangleAddress,
                                     uint32_t movingSphereAddress,
                                     uint32_t sweepEndAddress)
    {
        if (rdram == nullptr ||
            !isOrdinaryRdramRange(triangleAddress, 0x30u) ||
            !isOrdinaryRdramRange(movingSphereAddress, 0x14u) ||
            !isOrdinaryRdramRange(sweepEndAddress, 0x0Cu))
        {
            return HotShotsCollisionDecision::Unsupported;
        }

        double triangleMin[3] = {INFINITY, INFINITY, INFINITY};
        double triangleMax[3] = {-INFINITY, -INFINITY, -INFINITY};
        double coordinateScale = 1.0;

        for (uint32_t vertex = 0; vertex < 3; ++vertex)
        {
            for (uint32_t axis = 0; axis < 3; ++axis)
            {
                const float value = readFloat(rdram, triangleAddress + vertex * 0x10u + axis * 4u);
                if (!std::isfinite(value))
                {
                    return HotShotsCollisionDecision::Unsupported;
                }

                const double wideValue = static_cast<double>(value);
                triangleMin[axis] = std::min(triangleMin[axis], wideValue);
                triangleMax[axis] = std::max(triangleMax[axis], wideValue);
                coordinateScale = std::max(coordinateScale, std::abs(wideValue));
            }
        }

        double sweepStart[3]{};
        double sweepEnd[3]{};
        for (uint32_t axis = 0; axis < 3; ++axis)
        {
            const float startValue = readFloat(rdram, movingSphereAddress + axis * 4u);
            const float endValue = readFloat(rdram, sweepEndAddress + axis * 4u);
            if (!std::isfinite(startValue) || !std::isfinite(endValue))
            {
                return HotShotsCollisionDecision::Unsupported;
            }

            sweepStart[axis] = static_cast<double>(startValue);
            sweepEnd[axis] = static_cast<double>(endValue);
            coordinateScale = std::max(coordinateScale,
                                       std::max(std::abs(sweepStart[axis]), std::abs(sweepEnd[axis])));
        }

        const float radiusValue = readFloat(rdram, movingSphereAddress + 0x10u);
        if (!std::isfinite(radiusValue) || radiusValue < 0.0f)
        {
            return HotShotsCollisionDecision::Unsupported;
        }

        const double radius = static_cast<double>(radiusValue);
        // The guest solver tolerates 1.005 * radius in its plane test. Keep a larger
        // coordinate-scaled margin until the rare audit disagreements are understood.
        const double roundingMargin = coordinateScale * (32.0 * static_cast<double>(std::numeric_limits<float>::epsilon())) + 1.0e-4;
        const double expandedRadius = radius + radius * 0.01 + roundingMargin;

        for (uint32_t axis = 0; axis < 3; ++axis)
        {
            const double sweptMin = std::min(sweepStart[axis], sweepEnd[axis]) - expandedRadius;
            const double sweptMax = std::max(sweepStart[axis], sweepEnd[axis]) + expandedRadius;
            if (sweptMax < triangleMin[axis] || triangleMax[axis] < sweptMin)
            {
                return HotShotsCollisionDecision::DefinitelyDisjoint;
            }
        }

        return HotShotsCollisionDecision::PossibleContact;
    }
}

extern "C" uint32_t HotShotsCollisionAabbDecision(const uint8_t *rdram,
                                                  uint32_t triangleAddress,
                                                  uint32_t movingSphereAddress,
                                                  uint32_t sweepEndAddress)
{
    // Guest-positive results outside this AABB make it unsafe to skip the
    // reference solver until its call-site behavior and coordinate space match.
    const char *mode = std::getenv("HOTSHOTS_COLLISION_REBUILD");
    if (mode != nullptr && std::string_view(mode) == "cull")
    {
        return static_cast<uint32_t>(HotShotsCollisionDecision::Unsupported);
    }

    return static_cast<uint32_t>(decide(rdram, triangleAddress, movingSphereAddress, sweepEndAddress));
}
