#pragma once
#include <stdint.h>

// Pure scheduling/ACK state, shared by the loop and the network worker under a mutex.
struct RelayPolicy {
    bool desired = false, confirmed = false, hasAck = false;
    bool attempted = false, lastOk = false;
    uint32_t revision = 0, attemptedRevision = 0, ackRevision = 0;
    uint32_t lastAttempt = 0, lastAck = 0, failures = 0;
    void want(bool value) {
        if (desired != value) { desired = value; ++revision; }
    }
    bool due(uint32_t now, uint32_t heartbeat, uint32_t retry) const {
        return !attempted || revision != attemptedRevision ||
               uint32_t(now - lastAttempt) >= (lastOk ? heartbeat : retry);
    }
    void begin(uint32_t now) {
        attempted = true; attemptedRevision = revision; lastAttempt = now;
    }
    void finish(bool ok, bool value, uint32_t sentRevision, uint32_t now) {
        lastOk = ok;
        if (ok) { confirmed = value; ackRevision = sentRevision; lastAck = now; hasAck = true; }
        else ++failures;
    }
    bool online(uint32_t now, uint32_t freshMs) const {
        return hasAck && lastOk && uint32_t(now - lastAck) < freshMs;
    }
    bool synced(uint32_t now, uint32_t freshMs) const {
        return online(now, freshMs) && ackRevision == revision && confirmed == desired;
    }
};
