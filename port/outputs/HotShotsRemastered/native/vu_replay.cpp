#include "runtime/gs/gs_frontend.h"
#include "runtime/ps2_memory.h"
#include "runtime/ps2_vu1.h"

#include <array>
#include <charconv>
#include <chrono>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>

std::string hexText(uint64_t value)
{
    std::ostringstream text;
    text << std::hex << value;
    return text.str();
}

template <typename T>
void readCapture(const std::filesystem::path &file, T &value)
{
    std::ifstream input(file, std::ios::binary);
    if (!input.read(reinterpret_cast<char *>(&value), sizeof(value)) || input.peek() != std::char_traits<char>::eof())
        throw std::runtime_error("Invalid capture length: " + file.string());
}

int main(int argc, char **argv)
{
    if (argc != 3 && argc != 4)
    {
        std::cerr << "Usage: hotshots_vu_replay <capture-prefix> <iterations> [golden-file]\n";
        return 2;
    }
    try
    {
        using Clock = std::chrono::steady_clock;
        const std::string prefix = argv[1];
        unsigned iterations = 0;
        const char *const end = argv[2] + std::strlen(argv[2]);
        const auto parsed = std::from_chars(argv[2], end, iterations);
        if (parsed.ec != std::errc{} || parsed.ptr != end || iterations == 0)
            throw std::runtime_error("Iterations must be positive");
        std::array<uint8_t, PS2_VU1_CODE_SIZE> code{};
        std::array<uint8_t, PS2_VU1_DATA_SIZE> data{};
        std::array<uint32_t, 4> launch{};
        VU1State state{};
        readCapture(prefix + "-code.bin", code);
        readCapture(prefix + "-data.bin", data);
        readCapture(prefix + "-launch.bin", launch);
        readCapture(prefix + "-state.bin", state);

        auto memory = std::make_unique<PS2Memory>();
        auto gs = std::make_unique<GS>();
        auto vu = std::make_unique<VU1Interpreter>();
        if (!memory->initialize())
            throw std::runtime_error("PS2 memory initialization failed");
        std::memcpy(memory->getVU1Code(), code.data(), code.size());
        uint64_t packetBytes = 0;
        uint64_t digest = 14695981039346656037ull;
        const auto hash = [&](const void *buffer, size_t bytes)
        {
            const auto *p = static_cast<const uint8_t *>(buffer);
            for (size_t i = 0; i < bytes; ++i)
                digest = (digest ^ p[i]) * 1099511628211ull;
        };
        bool fingerprint = false;
        memory->setGifPacketCallback([&](const uint8_t *packet, uint32_t size)
        {
            if (fingerprint)
            {
                packetBytes += size;
                hash(&size, sizeof(size));
                hash(packet, size);
            }
        });
        const auto run = [&]
        {
            vu->state() = state;
            std::memcpy(memory->getVU1Data(), data.data(), data.size());
            vu->execute(memory->getVU1Code(), PS2_VU1_CODE_SIZE, memory->getVU1Data(), PS2_VU1_DATA_SIZE,
                        *gs, memory.get(), launch[0], launch[1], launch[2], launch[3]);
        };
        fingerprint = true;
        run();
        fingerprint = false;
        const auto &result = vu->state();
        hash(result.vf, sizeof(result.vf));
        hash(result.vi, sizeof(result.vi));
        hash(result.acc, sizeof(result.acc));
        hash(&result.q, sizeof(result.q));
        hash(&result.p, sizeof(result.p));
        hash(&result.i, sizeof(result.i));
        const std::array flags{result.r, result.mac, result.clip, result.status};
        hash(flags.data(), sizeof(flags));
        const std::array stop{result.ebit, result.haltAfterDelaySlot, result.stoppedByD, result.stoppedByT};
        hash(stop.data(), sizeof(stop));
        hash(memory->getVU1Data(), data.size());
        const uint64_t cycles = result.cycles;
        const uint32_t pc = result.pc;
        const auto start = Clock::now();
        for (unsigned i = 0; i < iterations; ++i)
            run();
        const auto elapsed = std::chrono::duration<double, std::milli>(Clock::now() - start);
        std::cout << "iterations=" << iterations << " elapsed_ms=" << elapsed.count()
                  << " cycles=" << cycles << " end_pc=" << pc << " packet_bytes=" << packetBytes
                  << " digest=" << std::hex << digest << '\n';

        if (const std::filesystem::path goldenPath = argc == 4 ? argv[3] : ""; !goldenPath.empty())
        {
            std::ifstream golden(goldenPath);
            if (!golden)
                throw std::runtime_error("Cannot open golden file: " + goldenPath.string());
            const std::string captureName = std::filesystem::path(prefix).filename().string();
            bool found = false;
            uint64_t expected = 0;
            std::string line;
            while (std::getline(golden, line))
            {
                const auto comment = line.find('#');
                if (comment != std::string::npos)
                    line.erase(comment);
                std::istringstream fields(line);
                std::string name;
                std::string digestText;
                unsigned expectedIterations = 0;
                if (!(fields >> name >> expectedIterations >> digestText))
                    continue;
                if (name != captureName)
                    continue;
                if (expectedIterations != iterations)
                    throw std::runtime_error("Golden entry for " + captureName + " expects " +
                                             std::to_string(expectedIterations) + " iterations, got " +
                                             std::to_string(iterations));
                const auto parsed = std::from_chars(digestText.data(), digestText.data() + digestText.size(),
                                                    expected, 16);
                if (parsed.ec != std::errc{} || parsed.ptr != digestText.data() + digestText.size())
                    throw std::runtime_error("Invalid golden digest for " + captureName + ": " + digestText);
                found = true;
                break;
            }
            if (!found)
                throw std::runtime_error("No golden entry for capture: " + captureName);
            if (digest != expected)
                throw std::runtime_error("Golden digest mismatch for " + captureName + ": expected 0x" +
                                         hexText(expected) + ", got 0x" + hexText(digest));
            std::cout << "golden=ok capture=" << captureName << " digest=0x" << std::hex << expected << '\n';
        }
    }
    catch (const std::exception &error)
    {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
