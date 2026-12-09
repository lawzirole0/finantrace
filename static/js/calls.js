(function () {
    var plugin = document.getElementById('call-plugin');
    if (!plugin) return;

    var meId = plugin.getAttribute('data-user-id');
    var ringOverlay = document.getElementById('ring-overlay');
    var activeOverlay = document.getElementById('active-call-overlay');
    var iceConfig = [];
    try {
        iceConfig = JSON.parse(document.getElementById('call-ice').textContent || '[]');
    } catch (e) {}

    var ui = 'idle';            // idle | calling | ringing | active
    var session = null;         // { id, role, peer }
    var pc = null;
    var localStream = null;
    var remoteStream = null;
    var audioEl = null;
    var pollTimer = null;
    var incomingTimer = null;
    var ringTimer = null;
    var timerTick = null;
    var iceFlusher = null;
    var myIceCache = [];
    var peerIceCursor = 0;
    var remoteDescReady = false;
    var pendingIces = [];
    var answerInitiated = false;
    var endInitiated = false;
    var activeUiShown = false;
    var justEnded = false;

    function csrf() {
        var m = document.querySelector('meta[name="csrf-token"]');
        if (m && m.content) return m.content;
        var c = document.cookie.match(/csrftoken=([^;]+)/);
        return c ? c[1] : '';
    }

    function post(url, fields) {
        var fd = new FormData();
        Object.keys(fields || {}).forEach(function (k) { fd.append(k, fields[k]); });
        return fetch(url, {
            method: 'POST',
            headers: { 'X-CSRFToken': csrf(), 'X-Requested-With': 'XMLHttpRequest' },
            body: fd
        }).then(function (r) { return r.json().catch(function () { return {}; }); });
    }

    function get(url) {
        return fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
            .then(function (r) { return r.json().catch(function () { return {}; }); });
    }

    function initials(name) {
        return (name || '?').trim().charAt(0).toUpperCase();
    }

    function setButtons(busy) {
        document.querySelectorAll('[data-call-id]').forEach(function (b) {
            b.disabled = busy;
            if (busy) b.classList.add('opacity-50', 'pointer-events-none');
            else b.classList.remove('opacity-50', 'pointer-events-none');
        });
    }

    function clearSession() {
        if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
        if (ringTimer) { clearTimeout(ringTimer); ringTimer = null; }
        if (timerTick) { clearInterval(timerTick); timerTick = null; }
        if (iceFlusher) { clearInterval(iceFlusher); iceFlusher = null; }
        if (pc) { try { pc.close(); } catch (e) {} pc = null; }
        if (localStream) {
            localStream.getTracks().forEach(function (t) { t.stop(); });
            localStream = null;
        }
        if (remoteStream) {
            remoteStream.getTracks().forEach(function (t) { t.stop(); });
            remoteStream = null;
        }
        if (audioEl) { audioEl.srcObject = null; audioEl.remove(); audioEl = null; }
        remoteDescReady = false;
        pendingIces = [];
        peerIceCursor = 0;
        myIceCache = [];
        answerInitiated = false;
        endInitiated = false;
        activeUiShown = false;
        session = null;
        ui = 'idle';
        ringOverlay.classList.add('hidden');
        activeOverlay.classList.add('hidden');
        setButtons(false);
    }

    function teardown(message) {
        if (justEnded) { clearSession(); return; }
        justEnded = true;
        clearSession();
        if (message) flash(message);
        setTimeout(function () { justEnded = false; }, 500);
    }

    function flash(text) {
        var box = document.createElement('div');
        box.style.cssText = 'position:fixed;top:80px;left:50%;transform:translateX(-50%);z-index:3000;background:#fff;border:1px solid #c3c5d9;border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.15);padding:12px 18px;font-size:13px;font-weight:700;color:#131b2e;';
        box.textContent = text;
        document.body.appendChild(box);
        setTimeout(function () { box.remove(); }, 2600);
    }

    function endMessage(reason) {
        return {
            declined: 'Call declined',
            missed: 'No answer',
            cancelled: 'Call cancelled',
            caller_hangup: 'Call ended',
            callee_hangup: 'Call ended',
            error: 'Call failed',
        }[reason] || 'Call ended';
    }

    function iceConfigFor() {
        var cfg = { iceServers: iceConfig.slice() };
        if (!cfg.iceServers.length) cfg.iceServers = [{ urls: ['stun:stun.l.google.com:19302'] }];
        return cfg;
    }

    function setupPeer() {
        pc = new RTCPeerConnection(iceConfigFor());
        if (localStream) {
            localStream.getTracks().forEach(function (t) { pc.addTrack(t, localStream); });
        }
        pc.onicecandidate = function (ev) {
            if (ev && ev.candidate) {
                myIceCache.push(ev.candidate.toJSON());
            }
        };
        pc.ontrack = function (ev) {
            remoteStream = ev.streams[0];
            if (!audioEl) {
                audioEl = document.createElement('audio');
                audioEl.autoplay = true;
                audioEl.playsInline = true;
                document.body.appendChild(audioEl);
            }
            audioEl.srcObject = remoteStream;
        };
        pc.onconnectionstatechange = function () {
            if ((pc.connectionState === 'failed' || pc.connectionState === 'disconnected') && ui === 'active' && !endInitiated) {
                endCall('error');
            }
        };
    }

    function flushMyIce() {
        if (!myIceCache.length) return;
        var batch = myIceCache.splice(0, myIceCache.length);
        post('/calls/' + session.id + '/ice/', { candidates: JSON.stringify(batch) });
    }

    function peerIceList() {
        if (!session || !session.call) return [];
        return session.role === 'caller' ? session.call.ice_from_callee : session.call.ice_from_caller;
    }

    function addPeerIces() {
        var list = peerIceList();
        if (!Array.isArray(list)) return;
        while (peerIceCursor < list.length) {
            var c = list[peerIceCursor++];
            if (remoteDescReady && pc) {
                pc.addIceCandidate(c).catch(function () {});
            } else {
                pendingIces.push(c);
            }
        }
    }

    function flushPendingIces() {
        if (!remoteDescReady) return;
        pendingIces.forEach(function (c) { if (pc) pc.addIceCandidate(c).catch(function () {}); });
        pendingIces = [];
    }

    function showRingCard(title, sub, actionsHtml) {
        var card = ringOverlay.querySelector('.w-full');
        card.innerHTML = '<div class="mx-auto w-20 h-20 rounded-full bg-[#1e5af9]/15 flex items-center justify-center text-3xl font-black text-[#1e5af9]" style="animation:finPulse 1.2s ease-in-out infinite;">' +
            initials((session && session.peer) ? session.peer.username : '') + '</div>' +
            '<p class="mt-4 text-xl font-black text-[#131b2e]">' + title + '</p>' +
            '<p class="mt-1 text-sm text-[#737687]">' + sub + '</p>' +
            '<div class="mt-6 flex items-center justify-center gap-3">' + actionsHtml + '</div>';
        ringOverlay.classList.remove('hidden');
    }

    function showActive(title, sub, withTimer) {
        var html =
            '<div class="relative w-24 h-24 rounded-full bg-[#1e5af9]/20 flex items-center justify-center text-4xl font-black text-white">' +
            initials(title) + '</div>' +
            '<div class="text-center">' +
            '<p class="text-2xl font-black text-white">' + title + '</p>' +
            '<p id="call-status-line" class="text-sm text-white/60 mt-1">' + sub + '</p>' +
            '</div>' +
            '<div id="call-timer" class="text-white/70 font-bold text-sm"></div>' +
            '<div class="flex items-center gap-4">' +
            '<button type="button" id="call-mute-btn" class="w-14 h-14 rounded-full bg-white/10 text-white flex items-center justify-center hover:bg-white/20 transition-all" title="Mute"><span class="material-symbols-outlined">mic</span></button>' +
            '<button type="button" id="call-end-btn" class="w-16 h-16 rounded-full bg-[#ba1a1a] text-white flex items-center justify-center shadow-lg hover:bg-[#9a1414] transition-all" title="End call"><span class="material-symbols-outlined" style="font-size:28px;">call_end</span></button>' +
            '</div>';
        activeOverlay.innerHTML = html;
        if (withTimer) startTimer();
        document.getElementById('call-mute-btn').addEventListener('click', function () {
            var t = localStream && localStream.getAudioTracks()[0];
            if (!t) return;
            var muted = !t.enabled;
            t.enabled = muted;
            document.getElementById('call-mute-btn').querySelector('.material-symbols-outlined').textContent = muted ? 'mic_off' : 'mic';
        });
        document.getElementById('call-end-btn').addEventListener('click', function () {
            endCall(session.role === 'caller' ? 'caller_hangup' : 'callee_hangup');
        });
        activeOverlay.classList.remove('hidden');
        ringOverlay.classList.add('hidden');
    }

    function startTimer() {
        var t0 = Date.now();
        if (timerTick) clearInterval(timerTick);
        timerTick = setInterval(function () {
            var s = Math.floor((Date.now() - t0) / 1000);
            var m = Math.floor(s / 60); s = s % 60;
            var el = document.getElementById('call-timer');
            if (el) el.textContent = (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
        }, 1000);
    }

    function endCall(reason) {
        if (!session || endInitiated) return;
        endInitiated = true;
        post('/calls/' + session.id + '/end/', { reason: reason });
        teardown('');
    }

    function finishRemoteDesc(result) {
        return result.then(function () {
            remoteDescReady = true;
            flushPendingIces();
            addPeerIces();
        }).catch(function () {});
    }

    function pollSession() {
        get('/calls/' + session.id + '/poll/').then(function (data) {
            if (!data.ok) { teardown(''); return; }
            var call = data.call;
            session.call = call;

            if (call.status !== 'ringing' && call.status !== 'active' && !endInitiated) {
                teardown(endMessage(call.end_reason));
                return;
            }

            if (call.status === 'active') {
                if (!activeUiShown) {
                    activeUiShown = true;
                    showActive(session.peer.username, 'In call', true);
                }
                applyRoleSignaling(call);
                return;
            }

            // still ringing
            applyRoleSignaling(call);
        }).catch(function () {});
    }

    function applyRoleSignaling(call) {
        if (session.role === 'caller') {
            if (call.answer && !answerInitiated) {
                answerInitiated = true;
                finishRemoteDesc(
                    pc.setRemoteDescription({ type: 'answer', sdp: call.answer })
                );
            }
        } else {
            if (call.offer && !answerInitiated) {
                answerInitiated = true;
                finishRemoteDesc(
                    pc.setRemoteDescription({ type: 'offer', sdp: call.offer })
                        .then(function () { return pc.createAnswer(); })
                        .then(function (answer) {
                            return pc.setLocalDescription(answer).then(function () {
                                return post('/calls/' + session.id + '/answer/', { sdp: answer.sdp });
                            });
                        })
                );
            }
        }
        addPeerIces();
    }

    function startPolling() {
        if (pollTimer) clearInterval(pollTimer);
        pollTimer = setInterval(pollSession, 1500);
        if (iceFlusher) clearInterval(iceFlusher);
        iceFlusher = setInterval(flushMyIce, 900);
        pollSession();
    }

    function beginRinging() {
        ui = 'ringing';
        showRingCard(
            session.peer.username, 'Incoming call…',
            '<button type="button" id="ring-accept" class="inline-flex items-center gap-2 px-5 py-3 rounded-full bg-[#006e2f] text-white font-black text-sm shadow-lg hover:bg-[#1b8a4a] transition-all"><span class="material-symbols-outlined">call</span>Accept</button>' +
            '<button type="button" id="ring-decline" class="inline-flex items-center gap-2 px-5 py-3 rounded-full bg-[#ba1a1a] text-white font-black text-sm shadow-lg hover:bg-[#9a1414] transition-all"><span class="material-symbols-outlined">call_end</span>Decline</button>'
        );
        ringTimer = setTimeout(function () { endCall('missed'); }, 30000);
        document.getElementById('ring-accept').addEventListener('click', function () {
            clearTimeout(ringTimer);
            acceptCall();
        });
        document.getElementById('ring-decline').addEventListener('click', function () {
            endCall('declined');
        });
    }

    function acceptCall() {
        navigator.mediaDevices.getUserMedia({ audio: true, video: false })
            .then(function (stream) {
                localStream = stream;
                setupPeer();
                okMediaForCall('Connecting…');
            })
            .catch(function () {
                endCall('error');
                flash('Could not access your microphone. Allow mic access in your browser.');
            });
    }

    function okMediaForCall(sub) {
        ui = 'active';
        if (!activeUiShown) {
            activeUiShown = true;
            showActive(session.peer.username, sub, false);
        }
        startPolling();
    }

    function showCallingUI() {
        ui = 'calling';
        showRingCard(
            session.peer.username, 'Calling…',
            '<button type="button" id="call-cancel-btn" class="inline-flex items-center gap-2 px-5 py-3 rounded-full bg-[#ba1a1a] text-white font-black text-sm shadow-lg hover:bg-[#9a1414] transition-all"><span class="material-symbols-outlined">call_end</span>End</button>'
        );
        document.getElementById('call-cancel-btn').addEventListener('click', function () {
            endCall('cancelled');
        });
    }

    function start(calleeId, calleeName) {
        if (ui !== 'idle') return;
        setButtons(true);
        post('/calls/start/' + calleeId + '/').then(function (data) {
            if (!data.ok) {
                setButtons(false);
                flash(data.error || 'Could not start the call.');
                return;
            }
            session = { id: data.call.id, role: 'caller', peer: data.call.peer };
            showCallingUI();
            navigator.mediaDevices.getUserMedia({ audio: true, video: false })
                .then(function (stream) {
                    localStream = stream;
                    setupPeer();
                    return pc.createOffer();
                })
                .then(function (offer) {
                    return pc.setLocalDescription(offer).then(function () {
                        return post('/calls/' + session.id + '/offer/', { sdp: offer.sdp });
                    });
                })
                .then(function () {
                    okMediaForCall('Calling…');
                })
                .catch(function () {
                    endCall('error');
                    flash('Could not start the call.');
                });
        });
    }

    function checkIncoming() {
        get('/calls/incoming/').then(function (data) {
            if (!data.ok || data.calls.length === 0) return;
            if (ui !== 'idle') return; // already in a call — ignore extra rings
            var ring = data.calls[0];
            session = { id: ring.id, role: 'callee', peer: ring.peer };
            beginRinging();
        }).catch(function () {});
    }

    document.querySelectorAll('[data-call-id]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            start(btn.getAttribute('data-call-id'), btn.getAttribute('data-call-name') || 'User');
        });
    });

    incomingTimer = setInterval(checkIncoming, 4000);

    window.finCall = { start: start };
})();