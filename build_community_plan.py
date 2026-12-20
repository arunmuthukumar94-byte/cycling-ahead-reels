"""Generate 52-day YouTube Community Post plan (Dec 21, 2026 - Feb 10, 2027)."""

import json
import os
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "community_posts_plan.json")

IMAGE_POSTS = [
    ("Carbon vs Steel: Why 1kg off your wheels feels like 2kg off your frame!", "Rotating mass matters when climbing steep ghats. Which upgrade made the biggest difference on your bike? Drop it below! 👇🚴‍♂️"),
    ("Never clamp a carbon top tube in a repair stand! ⚠️", "One tight squeeze can crush the ultra-thin carbon layup. Always clamp the seatpost instead! Save your frame. 🔧"),
    ("Zone 2 Magic: Ride slower to get faster! 🫀", "60-75% of your Max HR builds your aerobic engine without burning you out. Are you riding too hard on easy days?"),
    ("The 5-Second Pre-Ride Check That Saves Rides 🔍", "1. Tire PSI  2. Quick-release / Thru-axle  3. Brake bite  4. Chain lube. Which one do you forget most often?"),
    ("Drafting in a Peloton saves up to 30-40% energy! 🌬️🚴‍♂️", "Sitting smoothly behind a wheel cuts aerodynamic drag massively. Always hold a steady line—no half-wheeling!"),
    ("Why 28mm-32mm Road Tires Are FASTER Than 23mm! 🛞", "Wider tires at lower PSI absorb road buzz and roll faster on real Indian tarmac. What tire width are you running?"),
    ("Don't Bonk at KM 60! Fuel Every 30-45 Minutes 🍌⚡", "Your body stores ~90 mins of glycogen at tempo. Eat early before you feel hungry—bananas, dates, or energy chews!"),
    ("Headset Play Check on a Carbon Fork 🔧", "Hold the front brake and rock the bike forward—any knock means your headset needs preloading before tightening stem bolts."),
    ("05:30 AM Sunrise Miles Hit Different 🌅🚴‍♂️", "Cool air, empty highways, and filter coffee waiting at the turnaround. Who's riding early tomorrow morning?"),
    ("Always Use Carbon Assembly Paste (Never Grease) on Carbon Seatposts! 🛑", "Grease makes it slip and tempts you to over-tighten the clamp. Friction paste holds tight at safe torque (4-5 Nm)!"),
    ("Disc Brakes in Rain: Bed Them In Properly! 🌧️🛑", "Wet roads double stopping distance. Feather your brakes early before corners and keep oil/chain lube far away from rotors!"),
    ("Cadence 85-95 RPM vs Grinding Big Gears ⚙️", "Spinning lighter gears saves your knees and keeps your legs fresh for the final 20 km climb!"),
    ("BRM Mindset: Finish Strong, Not Fast Out of the Gate 🏅", "Pace the first 50 km conservatively—endurance rides are won in the second half! What's your next distance goal (100K / 200K / 300K)?"),
]

IMAGE_POLLS = [
    ("Which wheelset would you pick for your next upgrade?", ["Deep-Section Aero Carbon (50mm+)", "Ultra-Light Climbing Wheels (30mm)"]),
    ("Best fuel at a highway stop during a 100K ride?", ["Hot Tea + Bun / Banana", "Filter Coffee + Energy Bar"]),
    ("Which cockpit setup looks cleaner to you?", ["Integrated One-Piece Carbon Bar", "Classic Stem + Round Handlebar"]),
    ("Tubeless vs Inner Tubes for Indian roads?", ["Tubeless (Sealant Magic)", "TPU / Butyl Tubes (Easy Roadside Fix)"]),
    ("Favorite time to hit the road?", ["05:00 AM Sunrise Ride", "07:00 PM Night Ride with Lights"]),
    ("Which bike frame material wins your heart?", ["Aero Carbon Fiber", "Classic Titanium / Steel"]),
    ("Your ideal weekend ride?", ["Fast Group Peloton Sprint", "Solo Mountain Ghat Climb"]),
    ("Clipless pedals vs Flat pedals for city traffic?", ["Clipless (SPD / SPD-SL)", "Flats (Quick Foot-Down)"]),
    ("Which brake system do you trust on wet descents?", ["Hydraulic Disc Brakes", "Rim Brakes"]),
    ("Where do you track your rides?", ["Dedicated GPS Bike Computer", "Smartwatch / Phone Strava"]),
    ("Indoor trainer (Zwift) vs Rainy outdoor ride?", ["Indoor Smart Trainer", "Embrace the Rain Outdoors"]),
    ("Most satisfying bike maintenance task?", ["Waxing / Deep-Cleaning the Chain", "Dialing In Crisp Gear Shifting"]),
    ("Next big cycling milestone for you?", ["First 100 km Century", "200 km+ BRM Randonneur"]),
]

TEXT_POLLS = [
    ("How many km do you ride in an average week? 🚴‍♂️", ["Under 50 km", "50 - 150 km", "150 - 300 km", "300+ km (Beast Mode)"]),
    ("What's your biggest enemy on Indian roads? 😅", ["Headwind on the return leg", "Surprise potholes", "Chasing street dogs (Turbo Mode!)", "Traffic signals killing Zone 2"]),
    ("Have you ever forgotten to unclip at a traffic light? 😂", ["Yes, classic slow-motion fall!", "Almost, saved it last second", "Never—still on flat pedals", "I unclip 50 meters early!"]),
    ("What tire pressure (PSI) do you run on your road bike? 🛞", ["60 - 75 PSI (Tubeless/Wide)", "75 - 90 PSI", "90 - 105 PSI", "110+ PSI (Old School)"]),
    ("Your #1 reason for waking up at 5 AM on Sunday?", ["Chasing a new Strava PR", "Fitness & Zone 2 health", "Group ride banter & coffee", "Mental peace on empty roads"]),
    ("Biggest bike maintenance mistake you've made?", ["Over-tightening a bolt without torque wrench", "Getting chain lube on disc rotors", "Forgetting spare tube/pump", "None—I check everything!"]),
    ("Which cycling topic do you want more Tamil videos on?", ["Carbon Bike Safety & Torque", "Zone 2 & Endurance Training", "BRM Prep & Nutrition", "Gear Tuning & Puncture Fix"]),
    ("If you had ₹50,000 to upgrade your bike today, what goes first?", ["Carbon Wheelset", "Power Meter / GPS Computer", "Better Groupset", "Bike Fit + Kit"]),
    ("How often do you clean & lube your chain?", ["Every 100-150 km", "Once a week", "Only when it squeaks 😅", "I use hot-melt chain wax"]),
    ("What's the longest single ride you've completed?", ["25 - 50 km", "100 km (Century)", "200 km (BRM)", "300 km+"]),
    ("Do you wear a helmet on short 5 km rides too?", ["100% Always—no helmet, no ride", "Only on long highway rides", "Trying to make it a daily habit", "Yes, with front & rear lights"]),
    ("Favorite post-ride recovery meal?", ["Idli / Dosa + Sambar", "Eggs & Oats / Smoothie", "Filter Coffee & Banana", "Anything in sight!"]),
    ("What stops you from riding more often?", ["Work / Time schedule", "Weather / Rain / Heat", "Traffic safety concerns", "Nothing—I ride daily!"]),
]

QUIZZES = [
    ("At 35 km/h on a flat road, roughly how much of your pedaling effort goes into fighting AIR resistance (aerodynamic drag)? 🌬️", ["~25%", "~50%", "~80%", "~95%"], 2, "At 30-35 km/h on flat ground, ~80% of your power overcomes aerodynamic drag—which is why aero tuck & drafting matter so much!"),
    ("Why should you NEVER put regular grease on a carbon seatpost inside a carbon frame? 🛑", ["It melts the carbon resin", "It reduces friction, causing slipping & over-tightening", "It attracts rust", "It voids tire warranty"], 1, "Grease makes carbon slip, tempting riders to over-tighten the clamp and crack the seatpost. Always use carbon friction/assembly paste!"),
    ("What is the 'Ring of Death' on a carbon steerer tube? ⚠️", ["A worn-out chainring", "A circumferential score/crack from an over-tightened stem", "A flat tire mark", "A rusty headset bearing"], 1, "Over-tightening stem bolts or wrong spacer stack can score a ring around the carbon steerer, risking sudden failure!"),
    ("What does 'bonking' mean in cycling? 😵", ["Hitting a pothole", "Running out of muscle & liver glycogen energy", "Breaking a spoke", "Drafting a bus"], 1, "Bonking happens when glycogen stores deplete—fueling 40-60g carbs/hour prevents the crash!"),
    ("Which way should you tighten a 2-bolt or 4-bolt stem faceplate? 🔧", ["Top bolts 100%, then bottom", "Alternating X-pattern evenly to torque spec", "Left side first, then right", "As tight as possible by hand"], 1, "Tightening in an alternating X-pattern keeps the gap even and prevents crushing carbon bars!"),
    ("Why is a bicycle frame shaped using triangles? 📐", ["Looks faster", "Triangles resist deformation without bending", "Easier to paint", "Cheaper to ship"], 1, "A triangle is the only polygon that cannot change shape without changing side lengths—giving maximum stiffness at minimum weight!"),
    ("What does Zone 2 training primarily improve? ❤️", ["Maximum 5-second sprint", "Mitochondrial density & fat-burning endurance", "Upper body strength", "Track stand balance"], 1, "Zone 2 builds capillary & mitochondrial density so you burn fat efficiently and recover faster!"),
    ("If your gears skip ONLY in the middle of the cassette after tuning cable tension, what's the #1 suspect? ⚙️", ["Dirty saddle", "Bent rear derailleur hanger", "Low tire PSI", "Loose bottle cage"], 1, "Even a 2-3 mm bend in the derailleur hanger throws off alignment across the cassette!"),
    ("What happens to rolling resistance on rough asphalt when you switch from 23mm (120 PSI) to 28mm (80 PSI)? 🛞", ["Gets slower", "Rolls FASTER with better grip & comfort", "No change", "Doubles puncture risk"], 1, "Lower pressure on wider tires deforms over micro-bumps instead of bouncing your whole body weight upward!"),
    ("In a 4-bolt saddle rail clamp for oval carbon rails (7x9mm), what must you check? 🪑", ["Side-clamping ears match 7x9mm oval rails", "Use steel pliers", "Add grease to rails", "Ride without torque wrench"], 0, "Carbon rails are often 7x9mm oval and need compatible clamp ears + exact torque!"),
    ("After a helmet takes an impact in a crash (even if there's no visible crack), what should you do? 🪖", ["Keep using it for 5 years", "Replace it immediately—EPS foam compresses once", "Glue the shell", "Wash it in hot water"], 1, "EPS foam absorbs impact by crushing microscopically once—never reuse a crashed helmet!"),
    ("How much energy can drafting directly behind a rider in a smooth paceline save? 🚴‍♂️💨", ["5%", "10%", "25% - 35%", "75%"], 2, "Drafting in a tight paceline reduces aerodynamic drag by roughly 25-35%!"),
    ("Why do bridges feel colder than regular roads on a morning ride? 🌉❄️", ["Bridges have less sunlight", "Air cools the bridge deck from both top and bottom", "Asphalt is thicker", "Wind stops on bridges"], 1, "Unlike ground roads insulated by earth, a bridge loses heat from both top and bottom surfaces!"),
]


def main() -> None:
    start = datetime(2026, 12, 21, 18, 0, tzinfo=IST)
    end = datetime(2027, 2, 10, 18, 0, tzinfo=IST)
    plan = []

    day = start
    idx = 0
    while day <= end:
        cycle = idx % 4
        c_idx = idx // 4
        if cycle == 0:
            title, body = IMAGE_POSTS[c_idx]
            item = {
                "day": idx + 1,
                "date_ist": day.strftime("%Y-%m-%d"),
                "scheduled_ist": day.isoformat(),
                "type": "image",
                "type_label": "Image Post",
                "text": f"{title}\n\n{body}",
                "options": [],
                "correct_index": None,
                "explanation": "",
                "image_files": [f"yt_comm_img_{c_idx + 1:02d}.jpg"],
                "scheduled_in_studio": False,
            }
        elif cycle == 1:
            q, opts = IMAGE_POLLS[c_idx]
            item = {
                "day": idx + 1,
                "date_ist": day.strftime("%Y-%m-%d"),
                "scheduled_ist": day.isoformat(),
                "type": "image_poll",
                "type_label": "Image Poll",
                "text": q,
                "options": opts,
                "correct_index": None,
                "explanation": "",
                "image_files": [f"yt_comm_poll_{c_idx + 1:02d}_a.jpg", f"yt_comm_poll_{c_idx + 1:02d}_b.jpg"],
                "scheduled_in_studio": False,
            }
        elif cycle == 2:
            q, opts = TEXT_POLLS[c_idx]
            item = {
                "day": idx + 1,
                "date_ist": day.strftime("%Y-%m-%d"),
                "scheduled_ist": day.isoformat(),
                "type": "text_poll",
                "type_label": "Text Poll",
                "text": q,
                "options": opts,
                "correct_index": None,
                "explanation": "",
                "image_files": [],
                "scheduled_in_studio": False,
            }
        else:
            q, opts, corr, exp = QUIZZES[c_idx]
            item = {
                "day": idx + 1,
                "date_ist": day.strftime("%Y-%m-%d"),
                "scheduled_ist": day.isoformat(),
                "type": "quiz",
                "type_label": "Quiz",
                "text": q,
                "options": opts,
                "correct_index": corr,
                "explanation": exp,
                "image_files": [],
                "scheduled_in_studio": False,
            }

        plan.append(item)
        day += timedelta(days=1)
        idx += 1

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)

    print(f"Generated {len(plan)} YouTube Community posts ({plan[0]['date_ist']} -> {plan[-1]['date_ist']})")


if __name__ == "__main__":
    main()
