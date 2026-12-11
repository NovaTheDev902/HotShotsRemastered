#include "game_overrides.h"
#include "collision_rebuild_math.h"
#include "ps2_runtime.h"
#include "ps2_runtime_macros.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <string>

#ifdef _WIN32
#include <windows.h>
#endif

namespace
{
    constexpr uint32_t kSweptSphereTriangle = 0x00238C00u;
    constexpr uint32_t kOverlayActivationCallback = 0x00100A50u;

    enum class Mode : uint8_t
    {
        Disabled,
        Audit,
        Cull,
    };

    struct Counters
    {
        std::atomic<uint64_t> calls{0};
        std::atomic<uint64_t> disjoint{0};
        std::atomic<uint64_t> overlap{0};
        std::atomic<uint64_t> unsupported{0};
        std::atomic<uint64_t> falseCull{0};
        std::atomic<uint64_t> skippedSolver{0};
    };

    PS2Runtime::RecompiledFunction g_original = nullptr;
    PS2Runtime::RecompiledFunction g_originalOverlayActivation = nullptr;
    using CollisionAabbDecisionFn = uint32_t (*)(const uint8_t *, uint32_t, uint32_t, uint32_t);
    CollisionAabbDecisionFn g_aabbDecision = nullptr;
#ifdef _WIN32
    HMODULE g_collisionLogicModule = nullptr;
#endif
    Mode g_mode = Mode::Disabled;
    Counters g_counters;

    float readGuestFloat(const uint8_t *rdram, uint32_t address)
    {
        return std::bit_cast<float>(Ps2FastRead32(rdram, address));
    }

    bool isOrdinaryRdramRange(uint32_t address, uint32_t size)
    {
        for (uint32_t offset = 0; offset < size; offset += 4)
        {
            if (PS2Runtime::isSpecialAddress(address + offset))
            {
                return false;
            }
        }
        return true;
    }

    struct CollisionCallSnapshot
    {
        std::array<uint8_t, 0x30u> triangle{};
        std::array<uint8_t, 0x40u> result{};
        std::array<uint8_t, 0x14u> movingSphere{};
        std::array<uint8_t, 0x0Cu> sweepEnd{};
    };

    bool copyGuestRange(const uint8_t *rdram, uint32_t address, uint8_t *destination, uint32_t size)
    {
        constexpr uint32_t kRdramSize = 0x02000000u;
        if (rdram == nullptr || address >= kRdramSize || size > kRdramSize - address ||
            !isOrdinaryRdramRange(address, size))
        {
            return false;
        }

        std::memcpy(destination, rdram + address, size);
        return true;
    }

    bool captureCollisionCallSnapshot(const uint8_t *rdram,
                                     uint32_t triangleAddress,
                                     uint32_t resultAddress,
                                     uint32_t movingSphereAddress,
                                     uint32_t sweepEndAddress,
                                     CollisionCallSnapshot &snapshot)
    {
        return copyGuestRange(rdram, triangleAddress, snapshot.triangle.data(), snapshot.triangle.size()) &&
               copyGuestRange(rdram, resultAddress, snapshot.result.data(), snapshot.result.size()) &&
               copyGuestRange(rdram, movingSphereAddress, snapshot.movingSphere.data(), snapshot.movingSphere.size()) &&
               copyGuestRange(rdram, sweepEndAddress, snapshot.sweepEnd.data(), snapshot.sweepEnd.size());
    }

    uint32_t readSnapshotU32(const uint8_t *bytes, uint32_t offset)
    {
        uint32_t value = 0u;
        std::memcpy(&value, bytes + offset, sizeof(value));
        return value;
    }

    float readSnapshotFloat(const uint8_t *bytes, uint32_t offset)
    {
        return std::bit_cast<float>(readSnapshotU32(bytes, offset));
    }

    bool loadCollisionRebuildLogic()
    {
#ifdef _WIN32
        if (g_aabbDecision != nullptr)
        {
            return true;
        }

        std::filesystem::path logicPath;
        if (const char *configuredPath = std::getenv("HOTSHOTS_COLLISION_REBUILD_DLL");
            configuredPath != nullptr && configuredPath[0] != '\0')
        {
            logicPath = std::filesystem::path(configuredPath);
        }
        else
        {
            std::array<wchar_t, 32768> executablePath{};
            const DWORD pathLength = GetModuleFileNameW(nullptr,
                                                        executablePath.data(),
                                                        static_cast<DWORD>(executablePath.size()));
            if (pathLength == 0u || pathLength >= executablePath.size())
            {
                std::clog << "[hotshots:collision-rebuild] could not locate executable directory" << std::endl;
                return false;
            }
            logicPath = std::filesystem::path(std::wstring(executablePath.data(), pathLength)).parent_path() /
                        L"HotShotsCollisionRebuild.dll";
        }

        g_collisionLogicModule = LoadLibraryW(logicPath.c_str());
        if (g_collisionLogicModule == nullptr)
        {
            std::clog << "[hotshots:collision-rebuild] could not load native logic DLL '"
                      << logicPath.string() << "' error=" << GetLastError() << std::endl;
            return false;
        }

        g_aabbDecision = reinterpret_cast<CollisionAabbDecisionFn>(
            GetProcAddress(g_collisionLogicModule, "HotShotsCollisionAabbDecision"));
        if (g_aabbDecision == nullptr)
        {
            std::clog << "[hotshots:collision-rebuild] native logic DLL lacks HotShotsCollisionAabbDecision"
                      << std::endl;
            FreeLibrary(g_collisionLogicModule);
            g_collisionLogicModule = nullptr;
            return false;
        }

        std::clog << "[hotshots:collision-rebuild] loaded native logic DLL '"
                  << logicPath.string() << "'" << std::endl;
        return true;
#else
        std::clog << "[hotshots:collision-rebuild] external native logic DLL is supported on Windows only"
                  << std::endl;
        return false;
#endif
    }

    HotShotsCollisionDecision conservativeAabbCull(const uint8_t *rdram,
                                                   uint32_t triangleAddress,
                                                   uint32_t movingSphereAddress,
                                                   uint32_t sweepEndAddress)
    {
        if (g_aabbDecision == nullptr)
        {
            return HotShotsCollisionDecision::Unsupported;
        }

        const uint32_t decision = g_aabbDecision(rdram,
                                                 triangleAddress,
                                                 movingSphereAddress,
                                                 sweepEndAddress);
        if (decision > static_cast<uint32_t>(HotShotsCollisionDecision::DefinitelyDisjoint))
        {
            return HotShotsCollisionDecision::Unsupported;
        }
        return static_cast<HotShotsCollisionDecision>(decision);
    }

    void reportProgressIfDue(uint64_t callNumber, bool foundFalseCull)
    {
        if (!foundFalseCull && (callNumber & 0x3FFFu) != 0u)
        {
            return;
        }

        std::clog << "[hotshots:collision-rebuild] mode="
                  << (g_mode == Mode::Audit ? "audit" : "cull")
                  << " calls=" << g_counters.calls.load(std::memory_order_relaxed)
                  << " disjoint=" << g_counters.disjoint.load(std::memory_order_relaxed)
                  << " overlap=" << g_counters.overlap.load(std::memory_order_relaxed)
                  << " unsupported=" << g_counters.unsupported.load(std::memory_order_relaxed)
                  << " falseCull=" << g_counters.falseCull.load(std::memory_order_relaxed)
                  << " skippedSolver=" << g_counters.skippedSolver.load(std::memory_order_relaxed)
                  << std::endl;
    }

    void reportFalseCullCase(const uint8_t *rdram,
                             uint32_t entryReturnAddress,
                             uint32_t entryPc,
                             uint64_t callNumber,
                             uint32_t triangleAddress,
                             uint32_t resultAddress,
                             uint32_t movingSphereAddress,
                             uint32_t sweepEndAddress,
                             const CollisionCallSnapshot *beforeSolver)
    {
        std::clog << "[hotshots:collision-rebuild] falseCullCase call=" << callNumber
                  << " entry_ra=0x" << std::hex << entryReturnAddress
                  << " entry_pc=0x" << entryPc
                  << " tri=0x" << triangleAddress
                  << " result=0x" << resultAddress
                  << " start=0x" << movingSphereAddress
                  << " end=0x" << sweepEndAddress
                  << std::dec << std::setprecision(9);

        if (beforeSolver != nullptr)
        {
            std::clog << " preRadius=" << readSnapshotFloat(beforeSolver->movingSphere.data(), 0x10u)
                      << " preStartXYZ=(" << readSnapshotFloat(beforeSolver->movingSphere.data(), 0u) << ','
                      << readSnapshotFloat(beforeSolver->movingSphere.data(), 4u) << ','
                      << readSnapshotFloat(beforeSolver->movingSphere.data(), 8u) << ')'
                      << " preEndXYZ=(" << readSnapshotFloat(beforeSolver->sweepEnd.data(), 0u) << ','
                      << readSnapshotFloat(beforeSolver->sweepEnd.data(), 4u) << ','
                      << readSnapshotFloat(beforeSolver->sweepEnd.data(), 8u) << ')'
                      << " preVertices=";
            for (uint32_t vertex = 0; vertex < 3; ++vertex)
            {
                if (vertex != 0u)
                {
                    std::clog << ';';
                }
                const uint32_t offset = vertex * 0x10u;
                std::clog << '(' << readSnapshotFloat(beforeSolver->triangle.data(), offset) << ','
                          << readSnapshotFloat(beforeSolver->triangle.data(), offset + 4u) << ','
                          << readSnapshotFloat(beforeSolver->triangle.data(), offset + 8u) << ')';
            }
            std::clog << " preResultWords=";
            for (uint32_t word = 0; word < 16; ++word)
            {
                if (word != 0u)
                {
                    std::clog << ',';
                }
                std::clog << std::hex << readSnapshotU32(beforeSolver->result.data(), word * 4u);
            }
            std::clog << std::dec;
        }
        else
        {
            std::clog << " preSnapshot=unavailable";
        }

        std::clog << " postRadius=" << readGuestFloat(rdram, movingSphereAddress + 0x10u)
                  << " postStartXYZ=(" << readGuestFloat(rdram, movingSphereAddress) << ','
                  << readGuestFloat(rdram, movingSphereAddress + 4u) << ','
                  << readGuestFloat(rdram, movingSphereAddress + 8u) << ')'
                  << " postEndXYZ=(" << readGuestFloat(rdram, sweepEndAddress) << ','
                  << readGuestFloat(rdram, sweepEndAddress + 4u) << ','
                  << readGuestFloat(rdram, sweepEndAddress + 8u) << ')'
                  << " postVertices=";

        for (uint32_t vertex = 0; vertex < 3; ++vertex)
        {
            if (vertex != 0u)
            {
                std::clog << ';';
            }
            std::clog << '(' << readGuestFloat(rdram, triangleAddress + vertex * 0x10u) << ','
                      << readGuestFloat(rdram, triangleAddress + vertex * 0x10u + 4u) << ','
                      << readGuestFloat(rdram, triangleAddress + vertex * 0x10u + 8u) << ')';
        }

        if (isOrdinaryRdramRange(resultAddress, 0x40u))
        {
        std::clog << " postResultWords=";
            for (uint32_t word = 0; word < 16; ++word)
            {
                if (word != 0u)
                {
                    std::clog << ',';
                }
                std::clog << std::hex << Ps2FastRead32(rdram, resultAddress + word * 4u);
            }
            std::clog << std::dec;
        }

        std::clog << std::endl;
    }

    void finishWithZero(R5900Context *ctx)
    {
        setReturnU32(ctx, 0u);
        ctx->pc = getRegU32(ctx, 31);
    }

    void sweptSphereTriangleDispatch(uint8_t *rdram, R5900Context *ctx, PS2Runtime *runtime);

    bool installCollisionAfterSystemOverlay(PS2Runtime &runtime)
    {
        if (!runtime.hasFunction(kSweptSphereTriangle))
        {
            return false;
        }

        const PS2Runtime::RecompiledFunction current = runtime.lookupFunction(kSweptSphereTriangle);
        if (current == &sweptSphereTriangleDispatch)
        {
            return g_original != nullptr;
        }

        if (current == nullptr)
        {
            return false;
        }

        g_original = current;
        if (!runtime.replaceFunction(kSweptSphereTriangle, &sweptSphereTriangleDispatch))
        {
            g_original = nullptr;
            return false;
        }

        std::clog << "[hotshots:collision-rebuild] installed 0x238c00 after SYSTEM overlay activation" << std::endl;
        return true;
    }

    void overlayActivationDispatch(uint8_t *rdram, R5900Context *ctx, PS2Runtime *runtime)
    {
        if (g_originalOverlayActivation == nullptr)
        {
            finishWithZero(ctx);
            return;
        }

        // The callback's first argument is the overlay header. The original handler
        // validates it and then replaces whole address ranges in the dispatch table.
        // Save the ID before it changes $a0 while returning through the boot helper.
        const uint32_t headerAddress = getRegU32(ctx, 4);
        uint32_t overlayId = 0u;
        if (headerAddress <= 0x02000000u - 64u)
        {
            overlayId = Ps2FastRead32(rdram, headerAddress + 4u);
        }

        g_originalOverlayActivation(rdram, ctx, runtime);

        if (g_mode == Mode::Disabled)
        {
            return;
        }

        // 0x238c00 belongs to the SYSTEM overlay. The boot ELF is loaded before
        // that overlay's install_system() call populates the dispatch table, so
        // the boot-time descriptor watches this activation and binds afterwards.
        if (overlayId == 1u || g_original == nullptr)
        {
            if (!installCollisionAfterSystemOverlay(*runtime) && overlayId == 1u)
            {
                std::clog << "[hotshots:collision-rebuild] SYSTEM overlay still lacks 0x238c00; retrying on next overlay" << std::endl;
            }
        }
    }

    void sweptSphereTriangleDispatch(uint8_t *rdram, R5900Context *ctx, PS2Runtime *runtime)
    {
        if (g_original == nullptr || g_mode == Mode::Disabled)
        {
            if (g_original != nullptr)
            {
                g_original(rdram, ctx, runtime);
            }
            else
            {
                finishWithZero(ctx);
            }
            return;
        }

        const uint32_t callNumber = static_cast<uint32_t>(g_counters.calls.fetch_add(1, std::memory_order_relaxed) + 1u);
        const uint32_t entryReturnAddress = getRegU32(ctx, 31);
        const uint32_t entryPc = ctx->pc;
        const uint32_t triangleAddress = getRegU32(ctx, 4);
        const uint32_t resultAddress = getRegU32(ctx, 5);
        const uint32_t movingSphereAddress = getRegU32(ctx, 6);
        const uint32_t sweepEndAddress = getRegU32(ctx, 7);
        const HotShotsCollisionDecision decision = conservativeAabbCull(rdram,
                                                                        triangleAddress,
                                                                        movingSphereAddress,
                                                                        sweepEndAddress);

        if (decision == HotShotsCollisionDecision::DefinitelyDisjoint)
        {
            g_counters.disjoint.fetch_add(1, std::memory_order_relaxed);
            if (g_mode == Mode::Cull)
            {
                g_counters.skippedSolver.fetch_add(1, std::memory_order_relaxed);
                reportProgressIfDue(callNumber, false);
                finishWithZero(ctx);
                return;
            }

            CollisionCallSnapshot beforeSolver{};
            const bool hasBeforeSolver = captureCollisionCallSnapshot(rdram,
                                                                       triangleAddress,
                                                                       resultAddress,
                                                                       movingSphereAddress,
                                                                       sweepEndAddress,
                                                                       beforeSolver);
            g_original(rdram, ctx, runtime);
            const bool falseCull = getRegU32(ctx, 2) != 0u;
            if (falseCull)
            {
                g_counters.falseCull.fetch_add(1, std::memory_order_relaxed);
                reportFalseCullCase(rdram,
                                    entryReturnAddress,
                                    entryPc,
                                    g_counters.calls.load(std::memory_order_relaxed),
                                    triangleAddress,
                                    resultAddress,
                                    movingSphereAddress,
                                    sweepEndAddress,
                                    hasBeforeSolver ? &beforeSolver : nullptr);
            }
            reportProgressIfDue(callNumber, falseCull);
            return;
        }

        if (decision == HotShotsCollisionDecision::PossibleContact)
        {
            g_counters.overlap.fetch_add(1, std::memory_order_relaxed);
        }
        else
        {
            g_counters.unsupported.fetch_add(1, std::memory_order_relaxed);
        }

        g_original(rdram, ctx, runtime);
        reportProgressIfDue(callNumber, false);
    }

    void applyCollisionRebuild(PS2Runtime &runtime)
    {
        const char *requestedMode = std::getenv("HOTSHOTS_COLLISION_REBUILD");
        if (requestedMode == nullptr || requestedMode[0] == '\0' || std::string_view(requestedMode) == "0" ||
            std::string_view(requestedMode) == "off")
        {
            return;
        }

        if (std::string_view(requestedMode) == "audit")
        {
            g_mode = Mode::Audit;
        }
        else if (std::string_view(requestedMode) == "cull")
        {
            g_mode = Mode::Cull;
        }
        else
        {
            std::clog << "[hotshots:collision-rebuild] ignored unknown mode '" << requestedMode
                      << "' (use audit or cull)" << std::endl;
            return;
        }

        if (!loadCollisionRebuildLogic())
        {
            g_mode = Mode::Disabled;
            std::clog << "[hotshots:collision-rebuild] native logic unavailable; leaving guest solver active"
                      << std::endl;
            return;
        }

        if (!runtime.hasFunction(kOverlayActivationCallback))
        {
            g_mode = Mode::Disabled;
            std::clog << "[hotshots:collision-rebuild] overlay activation callback is not registered" << std::endl;
            return;
        }

        g_originalOverlayActivation = runtime.lookupFunction(kOverlayActivationCallback);
        if (g_originalOverlayActivation == nullptr ||
            g_originalOverlayActivation == &overlayActivationDispatch ||
            !runtime.replaceFunction(kOverlayActivationCallback, &overlayActivationDispatch))
        {
            g_originalOverlayActivation = nullptr;
            g_mode = Mode::Disabled;
            std::clog << "[hotshots:collision-rebuild] failed to watch SYSTEM overlay activation" << std::endl;
            return;
        }

        std::clog << "[hotshots:collision-rebuild] watching SYSTEM overlay activation; mode="
                  << (g_mode == Mode::Audit ? "audit" : "cull") << std::endl;
    }

    PS2_REGISTER_GAME_OVERRIDE("Hot Shots collision rebuild",
                               "SCUS_974.01",
                               0u,
                               0u,
                               applyCollisionRebuild);
}
