#include "runtime/gs/gs_hw_backend.h"
#include "runtime/gs/gs_threaded_backend.h"
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>

static void require(bool value, const char *message)
{
    if (!value) throw std::runtime_error(message);
}

int main(int argc, char **argv)
{
    try
    {
        _putenv_s("PS2X_GS_HW_SCALE", "3");
        std::vector<uint8_t> vram(4u * 1024u * 1024u);
        auto backend = GSThreadedBackend::MakeDefault();
        backend->Initialize(vram.data(), static_cast<uint32_t>(vram.size()));
        GSPresentationRequest request{};
        request.pmode = 1u | (1u << 5) | (128u << 8);
        request.dispfb1 = 10u << 9;
        request.display1 = (uint64_t(639) << 32) | (uint64_t(359) << 44);
        if (std::getenv("HOTSHOTS_RENDERDOC_TICK"))
        {
            backend->Present(request);
            request.vsyncTick = 1;
        }
        GSContext context{};
        context.frame.fbw = 10;
        context.scissor = {0, 639, 0, 359};
        context.zbuf.zmask = true;
        require(backend->ClearFramebuffer(context, 0xff000000u), "GPU clear failed");

        GSPrimitiveBatch sprite{};
        sprite.vertexCount = 2;
        sprite.state.context = context;
        sprite.state.prim.type = GS_PRIM_SPRITE;
        sprite.state.colclamp = 1;
        sprite.vertices[0].x = 100; sprite.vertices[0].y = 100;
        sprite.vertices[1].x = 300; sprite.vertices[1].y = 260;
        for (auto &vertex : sprite.vertices) { vertex.r = 255; vertex.a = 128; }
        backend->Submit(sprite);

        // An actual upload and textured draw exercise the native texture store.
        GSTransferCommand upload{};
        upload.direction = 0;
        upload.bitbltbuf.dbp = 0x2800;
        upload.bitbltbuf.dbw = 1;
        upload.bitbltbuf.dpsm = GS_PSM_CT32;
        upload.trxreg = {2, 2};
        backend->BeginTransfer(upload);
        const uint32_t green[4] = {0x8000ff00u, 0x8000ff00u, 0x8000ff00u, 0x8000ff00u};
        backend->UploadImage(reinterpret_cast<const uint8_t *>(green), sizeof(green));
        backend->TextureFlush();
        sprite.state.prim.tme = true;
        sprite.state.prim.fst = true;
        sprite.state.context.tex0.tbp0 = 0x2800;
        sprite.state.context.tex0.tbw = 1;
        sprite.state.context.tex0.psm = GS_PSM_CT32;
        sprite.state.context.tex0.tw = 1;
        sprite.state.context.tex0.th = 1;
        sprite.state.context.tex0.tcc = 1;
        sprite.state.context.tex0.tfx = 1;
        sprite.state.textureWidth = 2;
        sprite.state.textureHeight = 2;
        sprite.vertices[0].x = 340;
        sprite.vertices[1].x = 540;
        sprite.vertices[1].u = 32; sprite.vertices[1].v = 32;
        backend->Submit(sprite);

        GSPrimitiveBatch point{};
        point.vertexCount = 1;
        point.state.context = context;
        point.state.prim.type = GS_PRIM_POINT;
        point.state.colclamp = 1;
        point.vertices[0].x = 310.75f;
        point.vertices[0].y = 120.5f;
        point.vertices[0].b = 255;
        point.vertices[0].a = 128;
        backend->Submit(point);

        backend->Sync(GSSyncReason::Presentation);
        PresentationFrame frame = backend->Present(request);
        require(frame.width == 1920 && frame.height == 1080, "GPU did not render at 1920x1080");
        require(frame.pixels.size() == size_t(1920) * 1080 * 4, "GPU readback size mismatch");
        const auto channel = [&](unsigned x, unsigned y, unsigned c) {
            return frame.pixels[(size_t(y) * frame.width + x) * 4 + c];
        };
        require(channel(600,540,0) > 240 && channel(600,540,1) < 8, "untextured red sprite failed");
        require(channel(1320,540,1) > 240 && channel(1320,540,0) < 8, "uploaded green texture failed");
        require(channel(960,540,0) < 8 && channel(960,540,1) < 8, "sprite bounds or clear failed");
        for (unsigned y = 359; y < 364; ++y)
        {
            for (unsigned x = 929; x < 934; ++x)
            {
                const bool insidePoint = x >= 930 && x < 933 && y >= 360 && y < 363;
                require(channel(x, y, 2) == (insidePoint ? 255 : 0),
                        "GS point did not cover exactly one scaled pixel");
            }
        }
        if (argc > 1)
        {
            std::ofstream out(argv[1], std::ios::binary);
            out << "P6\n" << frame.width << ' ' << frame.height << "\n255\n";
            for (size_t i = 0; i < frame.pixels.size(); i += 4)
                out.write(reinterpret_cast<const char *>(frame.pixels.data() + i), 3);
            require(bool(out), "could not write GPU capture");
        }
        backend.reset(); // Includes draining the queue and destroying GL on its owner thread.
        std::cout << "PASS: native GPU 1920x1080 rendering, clear, sprites, points, texture upload/sampling, queue shutdown\n";
        return 0;
    }
    catch (const std::exception &error)
    {
        std::cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
}
