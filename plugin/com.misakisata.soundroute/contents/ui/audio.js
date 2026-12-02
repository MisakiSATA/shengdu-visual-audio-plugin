.pragma library

var GENERIC_APP_NAMES = [
    "chromium", "google chrome", "chrome", "firefox", "mozilla firefox",
    "webrtc voiceengine", "alsa plug-in", "libcanberra", "sdlaudio",
    "pipewire", "audio stream", "playback"
];

var PRETTY_BINARIES = {
    "yesplaymusic": "YesPlayMusic",
    "telegram": "Telegram",
    "telegram-desktop": "Telegram",
    "wechat": "WeChat",
    "wechatappex": "WeChat",
    "zcode": "ZCode",
    "steam": "Steam",
    "easyeffects": "Easy Effects",
    "chromium": "Chromium",
    "chromium-browser": "Chromium",
    "firefox": "Firefox",
    "spotify": "Spotify",
    "discord": "Discord",
    "mpv": "mpv",
    "vlc": "VLC",
    "obs": "OBS",
    "code": "VS Code"
};

function properties(object) {
    return object && object.properties ? object.properties : ({});
}

function property(object, key) {
    var map = properties(object);
    var value = map ? map[key] : undefined;
    return value === undefined || value === null ? "" : String(value).trim();
}

var _prettyBinaryCache = ({});

function prettyBinary(binary) {
    if (!binary) {
        return "";
    }
    var key = String(binary);
    if (_prettyBinaryCache[key] !== undefined) {
        return _prettyBinaryCache[key];
    }
    var normalized = key.toLowerCase()
        .replace(/\.bin$/, "")
        .replace(/\.exe$/, "");
    var pretty = PRETTY_BINARIES[normalized];
    if (!pretty) {
        pretty = normalized.split(/[-_.]/).filter(function (part) {
            return part.length > 0;
        }).map(function (part) {
            return part.charAt(0).toUpperCase() + part.slice(1);
        }).join(" ");
    }
    _prettyBinaryCache[key] = pretty;
    return pretty;
}

function isGenericApp(name) {
    return GENERIC_APP_NAMES.indexOf(String(name || "").toLowerCase()) >= 0;
}

function streamAppName(stream) {
    return property(stream, "application.name");
}

function streamBinary(stream) {
    return property(stream, "application.process.binary");
}

function streamTitle(stream) {
    var app = streamAppName(stream);
    var binary = streamBinary(stream);
    if (isGenericApp(app) && binary) {
        return prettyBinary(binary) || app || "应用音频";
    }
    return app || prettyBinary(binary) || property(stream, "node.name") || "应用音频";
}

function streamGroupKey(stream) {
    if (!stream) {
        return "";
    }
    var identity = streamBinary(stream).toLowerCase();
    if (!identity) {
        identity = streamAppName(stream).toLowerCase();
    }
    return streamTitle(stream).toLowerCase() + "|" + identity;
}

function streamOrigin(stream) {
    var title = streamTitle(stream);
    var app = streamAppName(stream);
    var binary = streamBinary(stream);
    if (app && app.toLowerCase() !== title.toLowerCase()) {
        return app;
    }
    var pretty = prettyBinary(binary);
    if (pretty && pretty.toLowerCase() !== title.toLowerCase()) {
        return pretty;
    }
    return property(stream, "media.name") || "应用音频";
}

function appIconName(stream) {
    var binary = streamBinary(stream).toLowerCase();
    var icon = property(stream, "application.icon_name");
    var app = streamAppName(stream).toLowerCase().replace(/\s+/g, "-");
    if (binary) {
        return binary;
    }
    if (icon) {
        return icon;
    }
    if (app) {
        return app;
    }
    return property(stream, "node.name").toLowerCase();
}

function monogram(text) {
    var value = String(text || "").trim();
    for (var i = 0; i < value.length; i++) {
        var c = value.charAt(i);
        if (c.trim().length > 0) {
            return c.toUpperCase();
        }
    }
    return "♪";
}

function sinkTitle(sink) {
    if (!sink) {
        return "未发现输出";
    }
    var description = String(sink.description || sink.name || "输出设备");
    if (sink.virtualDevice) {
        if (description.toLowerCase().indexOf("easy effects") >= 0) {
            return "Easy Effects";
        }
    }
    description = description
        .replace(/\s+Digital Stereo \(IEC958\)$/i, "")
        .replace(/\s+Digital Stereo \(HDMI\)$/i, "")
        .replace(/\s+Analog Stereo$/i, "")
        .replace(/\s+Digital Stereo$/i, "")
        .replace(/\s+Stereo$/i, "")
        .trim();
    if (/^Built-in Audio/i.test(description)) {
        return "内建音频";
    }
    if (description.length > 24) {
        var shortName = description.replace(/\s*\([^)]*\)/g, "").trim();
        if (shortName.length >= 3) {
            description = shortName;
        }
    }
    return description || "输出设备";
}

function sinkDetail(sink, streamCount) {
    if (!sink) {
        return "";
    }
    var state = "待机";
    if (sink.state === 1) {
        state = "传输中";
    } else if (sink.state === 2) {
        state = "就绪";
    }
    var kind = sink.virtualDevice ? "虚拟链路" : "音频设备";
    if (streamCount !== undefined && streamCount > 0) {
        return kind + " · " + streamCount + " 路接入";
    }
    return kind + " · " + state;
}

function sinkIconName(sink) {
    if (!sink) {
        return "audio-card-symbolic";
    }
    if (sink.virtualDevice) {
        return "audio-card-symbolic";
    }
    var form = String(sink.formFactor || "").toLowerCase();
    if (form.indexOf("head") >= 0) {
        return "audio-headphones-symbolic";
    }
    if (form.indexOf("speaker") >= 0 || form === "internal") {
        return "audio-speakers-symbolic";
    }
    return "audio-card-symbolic";
}

function volumeFraction(volume) {
    return Math.max(0.0, Math.min(1.0, Number(volume || 0) / 65536.0));
}

function volumePercent(volume) {
    return Math.round(volumeFraction(volume) * 100.0);
}

function volumeIcon(volume, muted) {
    if (muted || Number(volume || 0) <= 0) {
        return "audio-volume-muted-symbolic";
    }
    var percent = volumePercent(volume);
    if (percent < 34) {
        return "audio-volume-low-symbolic";
    }
    if (percent < 67) {
        return "audio-volume-medium-symbolic";
    }
    return "audio-volume-high-symbolic";
}

function clampVolume(value) {
    return Math.max(0, Math.min(65536, Math.round(value)));
}

function routeCountForStreams(streamCards, sinkIndex) {
    var count = 0;
    for (var i = 0; i < streamCards.length; i++) {
        if (streamCards[i] && Number(streamCards[i].deviceIndex) === Number(sinkIndex)) {
            count++;
        }
    }
    return count;
}
