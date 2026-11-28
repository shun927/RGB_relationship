#pragma once
#include <stdint.h>
#include "OrbConfig.h"

namespace orb {
struct Color { uint8_t r, g, b; };
enum class State { Normal, Giving, Mixed, Empty, Resetting };
struct PourFrame { uint8_t id; uint32_t event; uint16_t progress; Color color; };
inline Color blend(Color from, Color to, uint32_t elapsed, uint32_t duration) {
    if (elapsed >= duration) return to;
    const uint32_t left = duration - elapsed;
    return {uint8_t((from.r * left + to.r * elapsed) / duration),
            uint8_t((from.g * left + to.g * elapsed) / duration),
            uint8_t((from.b * left + to.b * elapsed) / duration)};
}

class Controller {
public:
    explicit Controller(uint8_t id, uint32_t eventSeed = 0) : id_(id), event_(eventSeed) {
        base_ = id == 0 ? Color{255,0,0} : id == 1 ? Color{0,255,0} : Color{0,0,255};
        color_ = target_ = base_;
    }
    State state() const { return state_; }
    Color color() const { return color_; }
    Color base() const { return base_; }
    // A stable state whose colour may be saved (no fade or pour in progress).
    bool settled(uint32_t now) const {
        return state_ == State::Normal || state_ == State::Empty ||
               (state_ == State::Mixed && now - mixStarted_ >= kMixFadeMs);
    }
    // Restore the colour kept in flash across OFF / battery sleep.
    void restore(Color c) {
        color_ = target_ = mixFrom_ = c;
        if (c.r == base_.r && c.g == base_.g && c.b == base_.b) state_ = State::Normal;
        else if (c.r == 0 && c.g == 0 && c.b == 0) state_ = State::Empty;
        else state_ = State::Mixed;
        clearFractions();
    }
    bool canReceive() const { return state_ != State::Giving && state_ != State::Resetting; }
    uint16_t progress(uint32_t now) const {
        const uint32_t elapsed = now - started_;
        return uint16_t(elapsed > kPourMs ? kPourMs : elapsed);
    }
    PourFrame frame(uint32_t now) const {
        // Stable 500ms credits keep loop jitter from changing the total received RGB.
        const uint16_t step=uint16_t(progress(now)/kSendMs*kSendMs);
        return {id_, event_, step, startColor_};
    }

    void tick(uint32_t now, bool upsideDown, bool shake) {
        animate(now);
        if (!upsideDown) armed_ = true;
        // Reset is a completed gesture, not continuously restarted while shaking.
        if (shake && (state_ == State::Giving || state_ == State::Mixed || state_ == State::Empty)) {
            startColor_ = color_;
            started_ = now;
            state_ = State::Resetting;
            armed_ = false;
            clearFractions();
            return;
        }
        if (state_ == State::Resetting) {
            if (now - started_ >= kResetMs) { color_ = target_ = base_; state_ = State::Normal; }
            return;
        }
        // The caller sends the final 5000ms frame before completing the pour.
        if (state_ == State::Giving) {
            if (!upsideDown) {
                target_ = mixFrom_ = color_;
                mixStarted_ = now;
                state_ = State::Mixed;
            }
            return;
        }
        if (upsideDown && armed_ && (state_ == State::Normal || state_ == State::Mixed)) {
            startColor_ = color_;
            target_ = color_;
            started_ = now;
            ++event_;
            state_ = State::Giving;
            armed_ = false;
            clearFractions();
        }
    }
    void finishPour() { color_ = target_ = {0,0,0}; state_ = State::Empty; clearFractions(); }

    // Observe even discarded frames. A reset or outgoing pour must not defer them.
    bool receive(const PourFrame &f, uint32_t now) {
        if (f.id > 2 || f.id == id_ || f.progress > kPourMs) return false;
        Track &t = tracks_[f.id];
        if (!t.seen || f.event != t.event) {
            // A new event starts a new observed interval; do not backfill its past.
            t = {true, f.event, f.progress, now, f.color};
            eligible_[f.id] = canReceive();
            return false;
        }
        if (!canReceive()) eligible_[f.id] = false;
        if (f.color.r != t.color.r || f.color.g != t.color.g || f.color.b != t.color.b ||
            f.progress <= t.progress) return false;
        const uint32_t delta = f.progress - t.progress;
        const uint32_t arrivalGap = now - t.at;
        const bool previousEligible = eligible_[f.id];
        t.progress = f.progress;
        t.at = now;
        eligible_[f.id] = canReceive();
        if (!canReceive() || !previousEligible || arrivalGap > kReceiveGapMs) return false;
        // No more than one normal interval per packet. Loss cannot turn into a jump.
        uint32_t credit = delta < kSendMs ? delta : kSendMs;
        if (arrivalGap < 150) return false; // bursts/backlog are not fresh contact
        animate(now);
        mixFrom_ = color_;
        mixStarted_ = now;
        target_.r = add(target_.r, f.color.r, credit, fractions_[0]);
        target_.g = add(target_.g, f.color.g, credit, fractions_[1]);
        target_.b = add(target_.b, f.color.b, credit, fractions_[2]);
        state_ = State::Mixed;
        return true;
    }
private:
    struct Track { bool seen = false; uint32_t event = 0; uint16_t progress = 0;
                   uint32_t at = 0; Color color = {0,0,0}; };
    static uint8_t add(uint8_t current, uint8_t incoming, uint32_t credit, uint32_t &fraction) {
        const uint32_t total = fraction + uint32_t(incoming) * credit;
        const uint32_t value = current + total / kPourMs;
        fraction = value >= 255 ? 0 : total % kPourMs;
        return uint8_t(value > 255 ? 255 : value);
    }
    void clearFractions() {
        for (auto &f : fractions_) f = 0;
        for (auto &e : eligible_) e = false;
    }
    void animate(uint32_t now) {
        if (state_ == State::Giving) color_ = blend(startColor_, {0,0,0}, now-started_, kPourMs);
        else if (state_ == State::Resetting) color_ = blend(startColor_, base_, now-started_, kResetMs);
        else if (state_ == State::Mixed) color_ = blend(mixFrom_, target_, now-mixStarted_, kMixFadeMs);
    }
    uint8_t id_;
    uint32_t event_;
    State state_ = State::Normal;
    Color base_, color_, target_, startColor_ = {0,0,0}, mixFrom_ = {0,0,0};
    uint32_t started_ = 0, mixStarted_ = 0, fractions_[3] = {};
    bool armed_ = true;
    Track tracks_[3];
    bool eligible_[3] = {};
};
}
