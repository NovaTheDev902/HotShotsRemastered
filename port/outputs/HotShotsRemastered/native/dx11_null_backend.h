#pragma once

#include "runtime/gs/gs_backend.h"

#include <algorithm>
#include <cstring>

namespace hotshots_dx11
{
    // DX11 owns the GS image and readback in live mode. Keep the existing GS
    // register and transfer parser while avoiding a second CPU raster copy.
    class NullRasterBackend final : public GSRasterBackend
    {
    public:
        void Initialize(uint8_t *, uint32_t) override {}
        void Reset() override { m_transfer = {}; }
        void Submit(const GSPrimitiveBatch &) override {}
        void LoadClut(const GSTex0Reg &, const GSTexClutReg &) override {}
        void BeginTransfer(const GSTransferCommand &command) override { m_transfer = command; }
        void UploadImage(const uint8_t *, uint32_t) override {}
        void Flush() override {}
        void TextureFlush() override {}
        void Sync(GSSyncReason) override {}
        PresentationFrame Present(const GSPresentationRequest &) override { return {}; }
        bool ClearFramebuffer(const GSContext &, uint32_t) override { return true; }

        uint32_t ConsumeLocalToHostBytes(uint8_t *dst, uint32_t maxBytes) override
        {
            if (dst && maxBytes != 0u)
                std::memset(dst, 0, maxBytes);
            return maxBytes;
        }

        uint32_t ReadVram(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t) const override { return 0u; }
        void WriteVram(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t) override {}
        void SnapshotVram(std::vector<uint8_t> &out) const override { out.clear(); }
        GSTransferSnapshot GetTransferSnapshot() const override
        {
            GSTransferSnapshot snapshot{};
            snapshot.direction = m_transfer.direction;
            snapshot.totalPixels = m_transfer.trxreg.rrw * m_transfer.trxreg.rrh;
            snapshot.x = m_transfer.trxpos.dsax;
            snapshot.y = m_transfer.trxpos.dsay;
            return snapshot;
        }

    private:
        GSTransferCommand m_transfer{};
    };
}
