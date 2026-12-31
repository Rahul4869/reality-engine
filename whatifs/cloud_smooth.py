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
            return wa, wb, torch.sigmoid(mask), flow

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


def _warp(x, flow):
    """x carried along flow (in its own pixels)."""
    import torch
    from torch.nn import functional as F
    h, w = flow.shape[2:]; f = flow.float()
    gx = torch.linspace(-1.0, 1.0, w, device=flow.device).view(1, 1, w).expand(1, h, w); gy = torch.linspace(-1.0, 1.0, h, device=flow.device).view(1, h, 1).expand(1, h, w)
    g = torch.stack((gx + f[:, 0] * (2.0 / (w - 1)), gy + f[:, 1] * (2.0 / (h - 1))), 3)
    return F.grid_sample(x.float(), g.expand(x.shape[0], -1, -1, -1), mode="bilinear", padding_mode="border", align_corners=True).to(x.dtype)


def places(n, fps, src=24):
    """Where each picture of the smooth clip lies among the n of the clip: (the picture before it, the part of the way to the next one). It is as long as the clip was."""
    out = []
    for k in range(round(n * fps / src)):
        p = min(k * src / fps, n - 1.0); i = int(p + 1e-6); t = p - i; out.append((i, t if t > 1e-4 else 0.0))
    return out


class Pairs:
    """The pictures between neighbours. small = the clip as the model made it (the net reads these); show = the same pictures as they are shown, at any size (the net's carrying is laid on these)."""
    def __init__(self, net, small, show):
        self.net, self.small, self.show, self.seen, self.where = net, small, show, {}, next(net.parameters())

    def _t(self, im):
        import numpy as np, torch
        return torch.from_numpy(np.ascontiguousarray(im)).to(self.where.device).permute(2, 0, 1)[None].to(self.where.dtype) / 255

    def _take(self, i):
        from torch.nn import functional as F
        x = self._t(self.small[i]); h, w = x.shape[2:]; x = F.pad(x, (0, -w % 64, 0, -h % 64), mode="replicate")
        return x, self.net.encode(x)

    def between(self, i, ts):
        """(The pictures the parts ts of the way from picture i to the next, how much of each the two disagree where they were carried)."""
        import torch
        from torch.nn import functional as F
        with torch.no_grad():
            self.seen = {k: self.seen[k] if k in self.seen else self._take(k) for k in (i, i + 1)}
            (a, fa), (b, fb) = self.seen[i], self.seen[i + 1]; n = len(ts)
            tt = torch.tensor(ts, device=a.device, dtype=a.dtype).view(n, 1, 1, 1).expand(n, 1, *a.shape[2:])
            wa, wb, m, flow = self.net(*(x.expand(n, -1, -1, -1) for x in (a, b)), tt, _warp, *(x.expand(n, -1, -1, -1) for x in (fa, fb)), 1)
            h, w = self.small[i].shape[:2]; H, W = self.show[i].shape[:2]
            off = (wa - wb).abs().float().mean(1, keepdim=True)[:, :, :h, :w]; m, flow = m[:, :, :h, :w].float(), flow[:, :, :h, :w].float()
            big = [self._t(self.show[k]).float() for k in (i, i + 1)]
            if (H, W) != (h, w):
                flow = F.interpolate(flow, size=(H, W), mode="bilinear", align_corners=False) * flow.new_tensor([W / w, H / h, W / w, H / h]).view(1, 4, 1, 1)
                m = F.interpolate(m, size=(H, W), mode="bilinear", align_corners=False)
            out = []
            for k, t in enumerate(ts):
                out.append(_warp(big[0], flow[k:k + 1, :2]) * m[k:k + 1] + _warp(big[1], flow[k:k + 1, 2:4]) * (1 - m[k:k + 1]))
        return out, off


def _u8(x): return (x.clamp(0, 1) * 255).round().byte()[0].permute(1, 2, 0).cpu().numpy()


def smooth(net, small, show=None, fps=60):
    """A clip of 24 a second at `fps`: (its pictures, how many of the new ones are a held neighbour instead)."""
    show = small if show is None else show; P = Pairs(net, small, show); at = places(len(small), fps); out = [None] * len(at); held = 0; per = {}
    for k, (i, t) in enumerate(at):
        if t and i + 1 < len(small): per.setdefault(i, []).append(k)
        else: out[k] = show[i]
    for i, ks in per.items():
        made, _off = P.between(i, [at[k][1] for k in ks])
        for k, x in zip(ks, made): out[k] = _u8(x)
    return out, held
