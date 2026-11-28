#include <cassert>
#include <initializer_list>
#include <utility>
#include <iostream>
#include "OrbController.h"
#include "OrbProtocol.h"
#include "OrbMotion.h"
#include "BatteryPolicy.h"
#include "BatteryGauge.h"
using namespace orb;
static void finishAnimation(Controller &c,uint32_t now) { c.tick(now+kMixFadeMs,false,false); }
int main() {
    // Complete end-to-end pour: the initially green orb becomes yellow in 5 seconds.
    Controller red(0,100), green(1);
    red.tick(100,true,false);
    const uint32_t start=100;
    for (uint32_t elapsed=0; elapsed<=5000; elapsed+=500) {
        red.tick(start+elapsed,true,false);
        PourFrame f=red.frame(start+elapsed);
        uint8_t bits[kDataBits]; pack(f,bits);
        PourFrame decoded;
        assert(unpack(bits,kDataBits,decoded));
        green.receive(decoded,start+elapsed+200);
        const uint8_t earned=green.color().r;
        assert(!green.receive(decoded,start+elapsed+201)); // radio duplicates add nothing
        assert(green.color().r==earned);
        finishAnimation(green,start+elapsed+200);
    }
    assert(green.color().r==255 && green.color().g==255 && green.color().b==0);
    assert(green.state()==State::Mixed);
    red.finishPour(); assert(red.state()==State::Empty && red.color().r==0);

    // Real loops do not land on exact timestamps: total RGB remains exactly 255.
    Controller jitterSender(0,500), jitterReceiver(1);
    jitterSender.tick(0,true,false);
    uint16_t previous=65535;
    for (uint32_t now=0;now<=5016;now+=24) {
        jitterSender.tick(now,true,false);
        const auto frame=jitterSender.frame(now);
        if (frame.progress!=previous) {
            jitterReceiver.receive(frame,now+200);
            previous=frame.progress;
        }
        jitterReceiver.tick(now+200,false,false);
    }
    jitterReceiver.tick(5400,false,false);
    assert(jitterReceiver.color().r==255);

    // MIXED is still receptive: a subsequent blue pour makes the orb white.
    for (uint16_t p=0; p<=5000; p+=500) {
        green.receive({2,200,p,{0,0,255}},7000+p);
        finishAnimation(green,7000+p);
    }
    assert(green.color().r==255 && green.color().g==255 && green.color().b==255);

    // Disconnect cannot turn missed intervals into an immediate color jump.
    Controller gap(1);
    gap.receive({0,1,0,{255,0,0}},0);
    gap.receive({0,1,500,{255,0,0}},500); finishAnimation(gap,500);
    const auto beforeGap=gap.color().r;
    gap.receive({0,1,3000,{255,0,0}},3000); finishAnimation(gap,3000);
    assert(gap.color().r==beforeGap);
    gap.receive({0,1,3500,{255,0,0}},3500); finishAnimation(gap,3500);
    assert(gap.color().r>beforeGap && gap.color().r<80);
    gap.receive({0,1,3500,{255,0,0}},4000); // duplicate, not a second contribution
    gap.receive({0,1,1000,{255,0,0}},4500); // reordered/older progress
    assert(gap.color().r<80);
    assert(!gap.receive({1,1,5000,{0,255,0}},5000)); // own id
    assert(!gap.receive({3,1,5000,{255,0,0}},5000));

    // Low-valued components accumulate fractional credit, rather than vanishing.
    Controller small(0);
    for (uint16_t p=0;p<=5000;p+=500) {
        small.receive({2,1,p,{0,0,1}},p); finishAnimation(small,p);
    }
    assert(small.color().b==1);

    // A shake aborts a pour even while inverted, then finishes a 3-second reset.
    Controller reset(0);
    reset.tick(0,true,false); reset.tick(1000,true,false);
    assert(reset.color().r==204);
    reset.tick(1000,true,true);
    assert(reset.state()==State::Resetting);
    reset.receive({2,5,0,{0,0,255}},1100);
    reset.receive({2,5,500,{0,0,255}},1600);
    reset.tick(4000,true,true); // shaking again must not restart the reset
    assert(reset.state()==State::Normal && reset.color().r==255 && reset.color().b==0);
    reset.tick(4020,true,false);
    assert(reset.state()==State::Normal); // still inverted: no accidental new pour
    reset.tick(4040,false,false); reset.tick(4060,true,false);
    assert(reset.state()==State::Giving);
    reset.tick(4560,false,false); assert(reset.state()==State::Mixed); // upright abort

    // millis wrap must not break a pour or reset.
    Controller wrap(2); const uint32_t wrapStart=UINT32_MAX-1000;
    wrap.tick(wrapStart,true,false); wrap.tick(wrapStart+2500,true,false);
    assert(wrap.color().b==127);
    wrap.tick(wrapStart+2500,true,true);
    wrap.tick(wrapStart+5500,true,false);
    assert(wrap.state()==State::Normal && wrap.color().b==255);

    // Reset rejection is not deferred: subsequent fresh packets can be accepted.
    Controller blocked(1);
    blocked.receive({0,1,0,{255,0,0}},0);
    blocked.receive({0,1,500,{255,0,0}},500); finishAnimation(blocked,500);
    blocked.tick(800,false,true);
    for (uint16_t p=1000;p<=3500;p+=500) blocked.receive({0,1,p,{255,0,0}},p);
    blocked.tick(3800,false,false);
    assert(blocked.state()==State::Normal && blocked.color().r==0);
    blocked.receive({0,1,4000,{255,0,0}},4000); finishAnimation(blocked,4000);
    assert(blocked.color().r==0); // first fresh frame starts an unblocked interval
    blocked.receive({0,1,4500,{255,0,0}},4500); finishAnimation(blocked,4500);
    assert(blocked.color().r>0 && blocked.color().r<30);

    // Every payload bit is checked, and old/wrong-size frames are rejected.
    PourFrame good{2,0x12345678,4500,{127,128,255}}, decoded;
    uint8_t bits[kDataBits]; pack(good,bits);
    for (size_t i=0;i<kDataBits;++i) {
        bits[i]^=1; assert(!unpack(bits,kDataBits,decoded)); bits[i]^=1;
    }
    assert(!unpack(bits,34,decoded));
    // A3 carries the low 12 bits of the event counter (compared only for equality).
    assert(unpack(bits,kDataBits,decoded) && decoded.event==(good.event & kEventMask));
    assert(decoded.progress==good.progress && decoded.color.b==255);
    // Frame length: start 9+4.5 ms, 54 data bits, stop pulse. Worst case well below A2's 217 ms.
    {
        uint32_t worstUs=9000+4500+560;
        for (size_t i=0;i<kDataBits;++i) worstUs+=560+1690;
        assert(kDataBits==54 && worstUs<140000);
    }

    // Motion is stable at tilt boundaries and a shake needs multiple impulses.
    MotionDetector motion;
    assert(!motion.update(0,0,-9.8f,0).upsideDown);
    assert(!motion.update(0,0,-9.8f,199).upsideDown);
    assert(motion.update(0,0,-9.8f,200).upsideDown);
    assert(motion.update(0,0,-7,210).upsideDown);
    // Strong but one-sided jolts (all above 1 g) are a single swing: never a shake.
    assert(!motion.update(30,0,-7,220).shake);
    assert(!motion.update(-30,0,-7,240).shake);
    assert(!motion.update(30,0,-7,260).shake);
    // Reset = shake in any orientation (kShakeNeedsUpsideDown is false by default).
    static_assert(!kShakeNeedsUpsideDown, "default rule: shake resets in any orientation");
    // 20 ms samples at 1 g, except: 'h' = |a| about 22 (above kShakeHigh), 'l' = |a| 2 (below kShakeLow).
    auto swings=[](MotionDetector &m, float zSign, std::initializer_list<std::pair<uint32_t,char>> marks, uint32_t end) {
        bool fired=false; auto it=marks.begin();
        for (uint32_t t=20;t<=end;t+=20) {
            char c=0; if (it!=marks.end() && it->first==t) { c=it->second; ++it; }
            const float x = c=='h' ? 20.0f : 0.0f, z = zSign*(c=='l' ? 2.0f : 9.8f);
            fired = m.update(x,0,z,t).shake || fired;
        }
        return fired;
    };
    MotionDetector bump; assert(!swings(bump,1,{{200,'h'},{240,'l'}},1500));             // ringing < 100 ms
    MotionDetector rebound; assert(!swings(rebound,1,{{200,'h'},{320,'l'}},1500));       // bump and rebound: 2 swings
    MotionDetector taps; assert(!swings(taps,1,{{200,'h'},{400,'h'},{600,'h'}},1500));   // taps: same side
    MotionDetector slow; assert(!swings(slow,1,{{200,'h'},{700,'l'},{1200,'h'},{1700,'l'}},2500)); // 4 swings over 1.5 s
    MotionDetector three; assert(!swings(three,1,{{200,'h'},{340,'l'},{480,'h'}},1500)); // 3 swings
    MotionDetector upright; assert(swings(upright,1,{{200,'h'},{340,'l'},{480,'h'},{620,'l'}},1500)); // ~3.5 Hz shake
    MotionDetector flipped; flipped.update(0,0,-9.8f,0);
    assert(swings(flipped,-1,{{200,'h'},{340,'l'},{480,'h'},{620,'l'}},1500));

    // Saved colour is restored with a matching state.
    Controller kept(1);
    kept.restore({255,255,0}); assert(kept.state()==State::Mixed && kept.color().r==255 && kept.color().g==255);
    kept.restore({0,0,0}); assert(kept.state()==State::Empty);
    kept.restore(kept.base()); assert(kept.state()==State::Normal);
    assert(kept.settled(0));
    kept.tick(0,true,false); kept.tick(300,true,false); assert(kept.state()==State::Giving && !kept.settled(300));

    // Voltage dips are not long-term low battery; sustained low battery sleeps.
    v6::BatteryPolicy battery;
    battery.update(3600,0,0); battery.update(3800,0,100);
    assert(!battery.shouldSleep() && battery.scalePercent()==100);
    battery.update(3600,0,200); battery.update(3600,0,7200);
    assert(battery.scalePercent()==35 && !battery.shouldSleep());
    battery.update(3800,0,7300); battery.update(3800,0,12300);
    assert(battery.scalePercent()==100);
    battery.update(3450,0,13000); battery.update(3450,0,22999);
    assert(!battery.shouldSleep());
    battery.update(3450,0,23000); assert(battery.shouldSleep());
    v6::BatteryPolicy usb; usb.update(0,5000,0); assert(!usb.shouldSleep());
    // BLE battery percent: monotonic, 0 % at the 3.5 V sleep level, 100 % near full charge.
    assert(v6::percentFromMv(3400)==0 && v6::percentFromMv(3500)==0 && v6::percentFromMv(4200)==100);
    assert(v6::percentFromMv(3770)==50 && v6::percentFromMv(3790)==55);
    for (uint32_t mv=3400, last=0; mv<=4300; mv+=5) { const uint8_t p=v6::percentFromMv(mv); assert(p>=last); last=p; }
    // Per-unit calibration: one tester reading sets a bounded offset.
    int32_t ofs=0;
    assert(v6::offsetFor(3850,3912,ofs) && ofs==62 && v6::applyOffset(3850,ofs)==3912);
    assert(v6::offsetFor(3950,3880,ofs) && ofs==-70 && v6::applyOffset(3950,ofs)==3880);
    assert(!v6::offsetFor(3500,3900,ofs));   // 400 mV: implausible, refused
    assert(!v6::offsetFor(3900,5000,ofs));   // not a single LiPo cell
    assert(!v6::offsetFor(0,3900,ofs));      // no reading yet
    assert(v6::applyOffset(100,-300)==0);
    // USB unplugged after dimming: brightness starts from 100% again (A3 fix).
    v6::BatteryPolicy unplug; unplug.update(3600,0,0); unplug.update(3600,0,7000);
    assert(unplug.scalePercent()==35);
    unplug.update(3700,5000,7100); assert(unplug.scalePercent()==100);
    unplug.update(3700,0,7200); assert(unplug.scalePercent()==100);
    // A second dip never flashes back up while dimming.
    unplug.update(3600,0,7300); unplug.update(3600,0,11800); const auto mid=unplug.scalePercent();
    unplug.update(3600,0,11900); assert(unplug.scalePercent()<=mid);
    v6::BatteryPolicy emergency; emergency.update(3100,0,0); assert(emergency.shouldSleep());
    v6::BatteryPolicy rollover; rollover.update(3450,0,UINT32_MAX-5000);
    rollover.update(3450,0,4999); assert(rollover.shouldSleep());
    std::cout << "PASS: pours, repeated mixing, loss/duplicates, reset, shake, A3 frame CRC, colour restore, battery policy\n";
}
