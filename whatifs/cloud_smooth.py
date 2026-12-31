"""SMOOTH CLIPS, on the machine: a small open net makes the pictures between a clip's 24 a second, so that a film of 60 shows 60 of them. See docs/CURRENT/SYSTEM.md."""
# The net: Practical-RIFE 4.25 (github.com/hzwer/Practical-RIFE, MIT, its README: the model downloads use the project's MIT licence). The layers below follow
# IFNet_HDv3_v4_25.py and warplayer.py of github.com/HolyWu/vs-rife (MIT, Copyright (c) 2021 HolyWu), whose releases hold the weights. It runs on torch only.
import hashlib, os, urllib.request

URL = "https://github.com/HolyWu/vs-rife/releases/download/model/flownet_v4.25.pkl"
SHA, AT = "", "flownet_v4.25.pkl"


def fetch(folder):
    """The net's 25 megabytes, by their own fingerprint: anything else is not kept."""
    b = urllib.request.urlopen(URL, timeout=120).read()
    if SHA and hashlib.sha256(b).hexdigest() != SHA: raise RuntimeError("the in-between net is not the one that was tried")
    with open(os.path.join(folder, AT), "wb") as f: f.write(b)


def _layers():
    import torch
    from torch import nn
    from torch.nn import functional as F

    def conv(i, o): return nn.Sequential(nn.Conv2d(i, o, 3, 2, 1), nn.LeakyReLU(0.2, True))

    class Head(nn.Module):
        def __init__(self):
            super().__init__(); self.cnn0, self.cnn1, self.cnn2 = nn.Conv2d(3, 16, 3, 2, 1), nn.Conv2d(16, 16, 3, 1, 1), nn.Conv2d(16, 16, 3, 1, 1)
            self.cnn3 = nn.ConvTranspose2d(16, 4, 4, 2, 1); self.relu = nn.LeakyReLU(0.2, True)
        def forward(self, x): return self.cnn3(self.relu(self.cnn2(self.relu(self.cnn1(self.relu(self.cnn0(x.clamp(0, 1))))))))

    class ResConv(nn.Module):
        def __init__(self, c):
            super().__init__(); self.conv = nn.Conv2d(c, c, 3, 1, 1); self.beta = nn.Parameter(torch.ones((1, c, 1, 1))); self.relu = nn.LeakyReLU(0.2, True)
        def forward(self, x): return self.relu(self.conv(x) * self.beta + x)

    class IFBlock(nn.Module):
        def __init__(self, i, c):
            super().__init__(); self.conv0 = nn.Sequential(conv(i, c // 2), conv(c // 2, c)); self.convblock = nn.Sequential(*[ResConv(c) for _ in range(8)])
            self.lastconv = nn.Sequential(nn.ConvTranspose2d(c, 4 * 13, 4, 2, 1), nn.PixelShuffle(2))
        def forward(self, x, flow, scale):
            x = F.interpolate(x, scale_factor=1.0 / scale, mode="bilinear")
            if flow is not None: x = torch.cat((x, F.interpolate(flow, scale_factor=1.0 / scale, mode="bilinear") / scale), 1)
            t = F.interpolate(self.lastconv(self.convblock(self.conv0(x))), scale_factor=scale, mode="bilinear")
            return t[:, :4] * scale, t[:, 4:5], t[:, 5:]

    class IFNet(nn.Module):
        def __init__(self):
            super().__init__(); self.block0 = IFBlock(7 + 8, 192)
            for i, c in enumerate((128, 96, 64, 32), 1): setattr(self, f"block{i}", IFBlock(8 + 4 + 8 + 8, c))
            self.encode = Head()

        def forward(self, a, b, t, warp, fa, fb, coarse):
            """From the pictures a and b and their encodings: the two as they are carried to the moment t, and how much of the first one to take."""
            flow = mask = feat = None; wa, wb = a, b
            for i, scale in enumerate((16, 8, 4, 2, 1)):
                block = getattr(self, f"block{i}")
                if flow is None: flow, mask, feat = block(torch.cat((a, b, fa, fb, t), 1), None, scale * coarse)
                else:
                    step, mask, feat = block(torch.cat((wa, wb, warp(fa, flow[:, :2]), warp(fb, flow[:, 2:4]), t, mask, feat), 1), flow, scale * coarse); flow = flow + step
                wa, wb = warp(a, flow[:, :2]), warp(b, flow[:, 2:4])
            return wa, wb, torch.sigmoid(mask)

    return IFNet, Head


def load(folder, device="cuda"):
    """The net, ready on `device` (half precision on a card)."""
    import torch
    IFNet, _head = _layers(); net = IFNet()
    said = torch.load(os.path.join(folder, AT), map_location="cpu", weights_only=True)
    said = {k[7:]: v for k, v in said.items() if k.startswith("module.")}
    lack = net.load_state_dict(said, strict=False).missing_keys
    if lack: raise RuntimeError("the in-between net is not whole")
    net.eval().to(device)
    return net.half() if device != "cpu" else net


class Pair:
    """Two neighbouring pictures of a clip (h, w, 3, whole numbers) held on the net's device; at(t) makes the picture that lies the part t of the way from the first to the second."""
    def __init__(self, net, coarse):
        self.net, self.coarse, self.seen, self.grid = net, coarse, {}, None
        self.where = next(net.parameters())

    def _take(self, im):
        import numpy as np, torch
        from torch.nn import functional as F
        x = torch.from_numpy(np.ascontiguousarray(im)).to(self.where.device).permute(2, 0, 1)[None].to(self.where.dtype) / 255
        h, w = x.shape[2:]; m = int(64 * max(1, self.coarse)); x = F.pad(x, (0, -w % m, 0, -h % m), mode="replicate")
        return x, self.net.encode(x)

    def set(self, a, b, ka, kb):
        import torch
        with torch.no_grad():
            self.seen = {k: v for k, v in self.seen.items() if k in (ka, kb)}
            for k, im in ((ka, a), (kb, b)):
                if k not in self.seen: self.seen[k] = self._take(im)
        (self.a, self.fa), (self.b, self.fb) = self.seen[ka], self.seen[kb]; self.h, self.w = a.shape[:2]

    def _warp(self, x, flow):
        import torch
        from torch.nn import functional as F
        h, w = flow.shape[2:]
        if self.grid is None or self.grid.shape[1:3] != (h, w):
            gx = torch.linspace(-1.0, 1.0, w, device=flow.device).view(1, 1, w).expand(1, h, w); gy = torch.linspace(-1.0, 1.0, h, device=flow.device).view(1, h, 1).expand(1, h, w)
            self.grid = torch.stack((gx, gy), 3).float(); self.div = torch.tensor([(w - 1) / 2, (h - 1) / 2], device=flow.device)
        g = self.grid + flow.float().permute(0, 2, 3, 1) / self.div
        return F.grid_sample(x.float(), g, mode="bilinear", padding_mode="border", align_corners=True).to(x.dtype)

    def at(self, t):
        """(the two pictures carried to t, how much of the first one to take), as tensors of the clip's own size."""
        import torch
        with torch.no_grad():
            tt = torch.full_like(self.a[:, :1], float(t))
            wa, wb, m = self.net(self.a, self.b, tt, self._warp, self.fa, self.fb, self.coarse)
        return wa[:, :, :self.h, :self.w].float(), wb[:, :, :self.h, :self.w].float(), m[:, :, :self.h, :self.w].float()
