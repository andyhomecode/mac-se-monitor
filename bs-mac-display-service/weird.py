"""How weird is something the government's selling? A long list of words, each rated from 0, an office chair, to 10, a mule named Ranger.

The words come from what's really been sold: 24,000 of the 378,000 lots that https://gsaauctions.gov has closed since 2016, read on December 28, 2026, and what was for sale that day. So there's a
"billy goat", which is a lawn mower, and a "mule", which might be a golf cart by Kawasaki but has also been a mule. The longest one that fits counts, so a laser printer isn't a laser.
Singular's enough: "tuba" is also "tubas". A price adds to it. To change what comes first in Surplus, change a number here."""
import functools
import math
import re

WORDS = {
    10: """
        horse named | mule named | feral | quarterhorse | mare | gelding | stallion | bison herd | live animal | elephant | camel saddle | monsters under the bed
        rocket engine | rocket | missile | space shuttle | external fuel tank | spacecraft | space capsule | space suit | spacesuit | moon rock | lunar | launch pad | launch mount | static test article | satellite bus
        submarine | submersible | bathysphere | periscope | torpedo | diving bell | hovercraft | dog sled | dogsled | airship | blimp | dirigible | zeppelin | hot air balloon | gyrocopter | autogyro
        black hawk | blackhawk | uh 60 | uh 60l | uh 60a | uh 1h | huey | chinook | ch 47 | ch 47f | ch 46e | ch 46 | apache | kc 10 | kc 135 | c 130 | c 146a | c 23 | dc 9 | dc9 | u 2 | f 16 | f 18 | b 52 | gulfstream | king air | havilland | dash 7 | dash 8 | challenger 650
        global 5000 | learjet | bombardier challenger | cessna citation | amphibious vehicle | amphibious marsh vehicle | half track | halftrack | tank turret | armored vehicle | armored personnel carrier | gamma goat
        lighthouse lens | fresnel lens | lighthouse station | ghost town | island | fire lookout | missile silo | bunker
        nuclear reactor | reactor fuel | fuel assembly | hot cell | cyclotron | particle accelerator | linear accelerator | wind tunnel | wave tank | anechoic | iron lung | electric chair | gallows
        taxidermy | mummy | sarcophagus | skull | skeleton | fossil | dinosaur | meteorite | rhinobatos | ostrich egg | shrunken head | narwhal | whale | shark jaw
        throne | suit of armor | chariot | crown jewel | tiara | faberge | enigma machine | ventriloquist | crystal ball | ouija | carousel horse | merry go round | ferris wheel | roller coaster | dunk tank
        polygraph chair | straitjacket | padded cell | jail cell | dentures | glass eye | embalming | casket lowering | hearse | coffin | casket | bitcoin | cryptocurrency""",
    9: """
        boeing | airbus | sikorsky parts | mooney | grumman | lockheed | northrop | wright brothers
        aircraft | airplane | helicopter | rotary wing | fixed wing | biplane | glider | seaplane | floatplane | jet | turboprop | dornier | beechcraft | beech | cessna | piper | sikorsky | eurocopter | bell 412 | bell 205 | bell uh | bombardier global | sherpa | aeromot
        turbofan | jet engine | aircraft engine | ejection seat | cockpit | cockpit simulator | flight simulator | train simulator | locomotive | caboose | railcar | rail car | train car | subway car | trolley bus | streetcar | snowcat | snow coach | half track carrier
        emerald | diamond set | crucible | platinum crucible | gold bar | gold bullion | krugerrand | doubloon | shipwreck | treasure | pirate | pirate ship
        human | cadaver | morgue | autopsy | mortuary | body bag | crematory | crematorium | exhumation | polygraph | lie detector | anatomical | dissection | specimen jar | leech | electroshock
        robot | robotic arm | robot arm | humanoid | exoskeleton | bomb disposal | bomb suit | bomb robot | blast chamber | decompression chamber | hyperbaric | altitude chamber | anti gravity | zero gravity
        electron microscope | mass spectrometer | dna sequencer | dna analyzer | dna synthesizer | supercomputer | cray | telescope mount | observatory | planetarium | radio telescope | seismograph | seismometer | geiger | geiger counter | radiation detector | nuclear
        pinball | jukebox | slot machine | roulette | claw machine | arcade | elvis | bagpipe | harp | pipe organ | church organ | harpsichord | theremin | tuba | bugle | gong | calliope
        yurt | sheep camp | gazebo | igloo dome | water tower | fire tower | drawbridge | ferry boat | ferryboat | ferry | paddlewheel | riverboat | houseboat | 1927 | 1865 | schooner | tall ship | canal lock | lifeboat | near shore lifeboat | airboat | dredge | floating crane
        khanjar | jambiya | scimitar | samurai | katana | sword | dagger | saber | sabre | musket | cannonball | battle axe | crossbow | blowgun | shield knight | knight | oryx | falconry | falcon hood | samovar
        nasa | apollo | white house | presidential | inaugural | autographed | signed photo | foreign gift | cold war | civil defense | fallout | top secret | captured | parachute | parachutist | paratrooper | bambi bucket""",
    8: """
        lamborghini | ferrari | bentley | rolls royce wraith | rolls royce | maserati | porsche | aston martin | mclaren | limousine | limo | hummer | crash test | crash test vehicle | crash test dummy | mannequin | manikin | ambulance simulator
        steinway | grand piano | accordion | sousaphone | baritone horn | trombone | saxophone | banjo | mandolin | violin | cello | sitar | lute | gibson | spanish guitar | drum set | xylophone | timpani | chimes
        emerald necklace | sapphire | ruby | tanzanite | diamond | rolex | audemars | vacheron | cartier | bvlgari | bulgari | piaget | chopard | breitling | gold coin | silver coin | peso | commemorative coin | shipwreck coin | cartouche | gold box | jade | amber | lapis | lupis | opal | pearl necklace | scrimshaw
        sculpture | statue | bust | bronze | tapestry | icon image | relief collage | etching | oil painting | goblet | chandelier | grandfather clock | palm tree clock | globe | cigar box | fur coat | fur | carved | porcelain vase | scroll | mosaic | totem | mask african | african style | cambodian
        yacht | sailboat | tugboat | tug | barge | catamaran | causeway | landing craft | trawler | interceptor vessel | cutter | buoy | sextant | foghorn | ship model | model vessel | anchor chain | diving | scuba | dive boat | dive helmet
        unmanned | uav | drone swarm | hexacopter | radar | doppler radar | weather radar | sonar | hydrophone | night vision | thermal imager | periscope sight | encryption | teletype | telegraph | rotary phone | morse | signal lamp
        magnetic resonance | mri | mri trailer | ct scanner | laser head | yag laser | pulsed laser | spectrometer | cryostat | vacuum chamber | glove box | clean room | cleanroom | environmental chamber | hydrogen generator | plasma | inconel | titanium | platinum | palladium | uranium | tritium | mercury vapor
        bank vault | vault door | safe cracking | printing press | coin press | linotype | letterpress | gavel | jury | jury chair | jury box | judge bench | judges bench | witness stand | courtroom | handcuff | shackle | fingerprint | sawmill | blacksmith | forging hammer | anvil | bell tower
        bowling alley | bowling ball | bounce house | inflatable costume | costume | mascot | puppet | popcorn | popcorn popper | cotton candy | snow cone | nacho | ice cream machine | frozen dessert | toy vending | doll house | dollhouse | chess set | backgammon | christmas tree | santa claus | disco | trampoline | playground
        zamboni | snowmaking | incinerator | rat trap | bear trap | mosquito trap | animal trap | animal cage | dog kennel | chicken coop | beehive | egg incubator | cattle chute | aquarium | terrarium | church pew | pew | altar | baptismal | dallah | theater seat | movie theater | typewriter | wheelwriter | religious""",
    7: """
        aircraft parts | aircraft part | aviation | aeronautical | airplane parts | aircraft test | propeller | rotor blade | transmission helicopter | turboshaft | turbine engine | nose cowling | tailcone | landing gear | windscreen aircraft | cockpit voice recorder | black box | wind tunnel model | control tower | runway | hangar | airport
        snow truck | deicer | airport firetruck | fire engine | fire truck | firetruck | ladder truck | pumper | brush truck | jaws of life | rescue sled | wildland | crash rescue | hmmwv | humvee | mrap | military vehicle | m1078 | deuce and a half | armored | bulletproof | ballistic | body armor
        telescope | microscope | dna | genetic analyzer | cytometer | centrifuge | accelerator | isotope | detector | hpge | oscillograph | anemometer | barograph | theodolite | gravity | magnetometer | spectrophotometer | chromatograph | cryogenic | liquid nitrogen | nitrogen | superconducting | optical bench | optical table | prism | hyperspectral | sequencer
        exam chair | dental chair | dental x ray | prosthetic | orthosis | surgical robot | corindus | robotics | bone saw | tissue processor | tissue stainer | microtome | embalmer | leg press | hearing booth | acoustic booth | sleep lab | defibrillator | phlebotomy | urine
        amphibious | argo | argo 6x6 | dune buggy | sand rail | motorhome | motor home | winnebago | camper | trolley | tram | double deck | school bus | street sweeper | septic tank truck | sod cutter | tub grinder | rock crusher | tunnel | boring machine | well drilling | drilling rig | demolition | wrecking ball | crane barge | ringer crane | gantry crane
        meals ready to eat | ready to eat meal | mre | military meal | humanitarian | rations | battlefield kitchen | field kitchen | field hospital | latrine | containerized latrine | shower system | decontamination | gas mask | hazmat | hazmat suit | chemical suit | tychem | radiation | biological | morale boat
        shell casing | brass casing | brass shell casing | ammo casing | ammunition | bullet casing | spent brass | fired brass | frangible powder | copper pile | scrap brass | barbed wire | razor wire | tank barrier | concrete barrier | guard shack | guard tower | bollard
        sauna | hot tub | whirlpool | bathtub | rowing shell | kayak | canoe | raft | pontoon | dock floating | jet ski | snowmachine | unicycle | tricycle | segway | go kart | hoverboard | flying pigeon | bobsled | luge | zip line | climbing wall | parallel bars | trapeze | dive board
        crucifix | menorah | rosary | hymnal | flag | medal | medallion | trophy | plaque | crest | uniform | helmet | antique | vintage | victorian | gothic | collectible | memorabilia | artifact | museum | curio | novelty | rare | gold plated | silver tray | filigree | perfume | samovar set | tea set | saki set
        microfilm | microfiche | overhead projector | film projector | slide projector | reel to reel | phonograph | record player | polaroid | hasselblad | darkroom | cassette | vhs | floppy | punch card | mainframe | virtual reality | hologram""",
    6: """
        manufactured housing | mhu | bell | residue | precious metal | cement truck | bar bell | tractor antique
        boat | vessel | ship | marine propulsion | safe boat | safeboat | boston whaler | skiff | inflatable boat | rigid inflatable | outboard | lifeboat parts | life raft | oil containment | oil spill | oil pollution | oil boom | shrimp | fishing | lobster | tanker | water truck | potable water
        locomotive parts | bridge | girder | truss | silo | grain | windmill | wind turbine | solar | hydro | dam | turbine | generator plant | fuel cell | power plant | gas turbine | phase shifting transformer | boiler | furnace | kiln | foundry | smelter | cement mixer | batching plant | concrete boom | asphalt
        tracked | crawler | excavator | bulldozer | backhoe loader | road grader | scraper | dragline | logging | chipper | stump grinder | snow plow truck | snow blower truck | groomer | combine | corn planter | cotton picker | hay baler | tree spade | post hole | irrigation | greenhouse | mushroom
        tele sitting | satellite | iridium | antenna | antenna tower | transmitter | radio station | studio lighting | video production | scrims | broadcast | theater lighting | dolby | public address | siren | megaphone | walkie talkie
        thermal | infrared | x ray | endoscope | laparoscope | anesthesia | surgical laser | laser | c arm | retinal camera | slit lamp | keratometer | field analyzer | wound | bariatric | hyperthermia | steam sterilizer | sterilizer | autoclave | fume hood | freeze dryer | blood | blood draw | hematology | sedimentation | electrophysiology | bio med
        borescope | videoscope | oscilloscope | signal generator | spectrum analyzer | calibrator | load frame | tensile | hardness tester | vibration | humidity generator | environmental test | metal detector | walk through metal | smoke evacuation | explosive | detonator | blasting | tear gas | riot | baton | taser | holster | knife | knives | pocket knife | multi tool | swiss army | corkscrew
        watch | wristwatch | jewelry | jewellery | jewelery | jewery | necklace | bracelet | earring | ring gold | gold | silver | gemstone | pendant | cufflink | fountain pen | montblanc | mont blanc | designer | handbag | purse | louis vuitton | gucci | chanel | hermes | rug | silk | cashmere | crystal glass | vase | painting | portrait | canvas art | artwork | wall art | lithograph | pottery | ceramic
        piano | guitar | drum | musical | organ | keyboard synthesizer | speaker stage | stage | theater | karaoke | pool table | billiard | foosball | ping pong | table tennis | air hockey | shuffleboard | xbox | playstation | nintendo | video game | game console | toy | doll | puzzle | sports car | corvette | camaro | mustang | challenger | charger hellcat | motorcycle | harley | harley davidson | royal enfield | scooter
        tent | alaska structures | tarp giant | airbeam | modular building | mobile home | manufactured home | fema | guard house | cabin | shed | barn | storage container | conex | refrigerated container | refrigerated storage | walk in freezer | walk in cooler | pizza oven | deep fryer | kettle | meat slicer | bakery | brewery | still | distill | wine | whiskey | cigar | bladder scan | bladderscan | dialysis""",
    5: """
        drone | quadcopter | dji | gps | gnss | surveying | surveyor | total station | lidar | weather station | flowmeter | soil | water quality | water purification | reverse osmosis | desalination | pump giant | sewer | manhole | pipe inspection | vacuum truck | vactor | hydroseeder | mulcher | street flusher | paving | road roller | compactor
        elevator | escalator | forklift | crane | hoist | boom lift | scissor lift | bucket truck | tow truck | wrecker | dump truck | flatbed truck | semi truck | tractor trailer | peterbilt | kenworth | freightliner | mack | oshkosh | international truck | stake bed | bus | ambulance | police interceptor | police | patrol | armory | evidence | detention | inmate | prison
        dozer | loader | excavating | grader | caterpillar | bobcat | skid steer | tractor | john deere | sprayer | harvester | seeder | fire plow | fire pump | fire fighting | firefighting | fire hose | fire extinguisher | extinguisher | firefighter | turnout | scba | respirator | rescue | stretcher | gurney | evacuation | first aid | trauma
        welding | welder | milling machine | drill press | metal shear | sheet metal | press brake | band saw | plasma cutter | cnc | grinder | compressor | sandblaster | paint booth | sewing machine | embroidery | upholstery | loom | bindery | binding | folder inserter | laminator | sign maker | engraver | plotter | shrink wrap | conveyor | packaging
        treadmill | exercise | elliptical | recumbent | weight bench | gym | gymnastic | rehab | physical therapy | wheelchair | patient lift | hospital bed | surgical | surgical table | operating table | podiatry | optometry | ophthalmic | audiometer | massage | therapy | moist heat | sharps | scrubs dispenser | pharmacy | pill counter | tablet counter | veterinary | kennel
        snowmobile | ski doo | skidoo | polaris | arctic cat | atv | utv | all terrain | golf cart | club car | electric vehicle | low speed vehicle | gem e2 | bicycle | trike | hand pedaled | e bike | trailer boat | horse trailer | livestock trailer | camper trailer | travel trailer | fifth wheel | toy hauler
        projector | telescope tripod | camcorder | camera | video camera | security camera trailer | security camera | surveillance | body camera | intercom | radio duplexer | radio | motorola | vhf | uhf | torque tester | vintage torque | tester | resistance substitutor | laser energy | motor generator | pressure washer | iphone | ipad | ultrasound | catheter | ventilator | incubator | tank | containment | lathe""",
    4: """
        drill | meter | multimeter | goggles | binoculars | garmin | gpsmap | hyster | mixer | spreader | seed | food | water | snow | energy | hydraulic | pneumatic | carrier | press | recorder | agilent | live edge | thermostat | conduit
        backhoe | mower attachment | auger | plow | snowplow | snow blower | snowblower | trencher | rototiller | tiller | wood chipper | chainsaw | chain saw | generator | light tower | air conditioner | rooftop | water heater | heater | chiller | pump | tank fuel | above ground storage | fuel | transformer | bushing | circuit breaker | switchgear | electrical | wire | cable | copper | aluminum | steel | scrap metal | metal | pipe | valve | motor | engine | gearbox | tire
        exam table | infusion pump | iv pump | patient monitor | wearable patient monitor | pulse oximeter | ekg | electrocardiograph | incubator lab | hot plate | stir plate | balance scale | scale | pallet scale | lab equipment | laboratory | laboratory equipment | scientific | scientific equipment | test equipment | instrument | analyzer | thermometer | medical ultrasound | glucose | syringe | bandage | nitrile | mask | n95 | gown | glove | wipes | sanitizer | coverall | tyvek | face shield
        ice machine | ice maker | oven | range stove | stove | griddle | dishwasher | food service | kitchen | kitchen equipment | refrigerator | freezer | washer | dryer | vending machine | bottled water | sink | toilet | shower base | shower | lumber | fence | fencing | gate | roofing | flooring | carpet tile | ceiling tile | brick | paint | door | overhead door | window
        tool | hand tool | power tool | tool box | toolbox | tool chest | wrench | socket | saw | sander | jack | ladder | scaffold | workbench | vise | lawn sweeper | floor buffer | floor scrubber | carpet cleaner | lift table | pallet jack | hand truck | dolly | cart | electric cart | kawasaki mule | billy goat | mule | gator | john deere gator | outdoor | camping | sleeping bag | backpack | boot | clothing | shoe | parka | blanket | towel | hull | telepresence | apple""",
    3: """
        trailer | truck | pickup | suv | lexus | mercedes | mercedes benz | bmw | audi | cadillac | jaguar | land rover | range rover | tesla | infiniti | acura | jeep | van | minivan | sedan | wagon | crewcab | crew cab | chevrolet | chevy | ford | dodge | gmc | ram | toyota | honda | nissan | hyundai | kia | subaru | mazda | volkswagen | volvo | chrysler | santa fe | crown victoria | motor scooter
        patient | unit | tie down | spare | seat | platform | pallet | utility | midnight | express""",
    2: """
        cleaning system | cleaning | hospital | medical | system | machine | module | adapter | power | digital | tubing | hose
        lawn mower | mower | riding mower | zero turn | leaf blower | trimmer | string trimmer | edger | vacuum | vacuum cleaner | shop vac | sweeper | fan | lamp | light | lighting | light fixture | fluorescent | television | tv | dvd player | vcr | speaker | headset | microphone | telephone | phone | phone system | voip | avaya | polycom | conference phone | teleconference | teleconferencing | video conferencing | calculator
        safe | file safe | mosler | shredder | paper shredder | paper cutter | postage | pitney bowes | mail machine | time clock | clock | whiteboard | easel | podium | lectern | picture frame | frame | mirror | locker | storage | shelving | shelf | rack | pallet rack | bin | tote | case | pelican case | bag | box | bucket | barrel | drum storage
        medical supply | medical supplies | medical property | medical equipment | medical cart | med cart | hospital supplies | supplies | equipment | misc equipment | electronics | electronic equipment | battery | charger | ups power | power supply | step down transformer | book | binder | sign | household | personal property | kit | part | component | accessory | vehicle part""",
    0: """
        chair | office chair | task chair | ergonomic | ergonomic chair | stool | table | conference table | desk | workstation | rolling workstation | cubicle | cabinet | file cabinet | filing cabinet | lateral file | credenza | cradenza | hutch | bookcase | bookshelf | sofa | couch | loveseat | dresser | wardrobe | wardrobe cabinet | nightstand | mattress | bed frame | furniture | office furniture | misc furniture | furnishings
        printer | laser printer | laser jet | laserjet | officejet | deskjet | designjet | copier | photocopier | scanner | flatbed scanner | document scanner | fax | fax machine | toner | toner cartridge | ink cartridge | cartridge | drum toner | multifunction | bizhub | imageclass | image runner | konica | ricoh | xerox | lexmark | canon copier | brother | e waste | medical printer
        computer | desktop | desktop cpu | laptop | notebook | elitebook | probook | prodesk | latitude | lattitude | optiplex | precision | thinkpad | poweredge | server | cpu | monitor | flat screen | lcd | lcd monitor | keyboard | mouse | docking station | dock laptop | hard drive | memory | router | switch | network switch | catalyst | cisco | firewall | aruba | networking | network | mobility controller | tablet | software | dell | hp | hewlett packard | lenovo | acer | epson | okidata
        office | office supplies | office equipment | office desk | paper | copy paper | napkin | dispenser | hole punch | hole puncher | stapler | trash can | recycling bin | misc | miscellaneous | assorted | misc property | various | lot of misc""",
}
LONGEST = 5                                                 # words in one of them
PLAIN = 3                                                   # something none of the words fit. It's more interesting than a chair


def _flat(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


@functools.lru_cache(None)
def ratings():
    """{word: its rating}. One that's in there twice has the higher one."""
    out = {}
    for n, many in WORDS.items():
        for w in re.split(r"[|\n]", many):
            if w := _flat(w):
                out[w] = max(n, out.get(w, 0))
    return out


def _singular(w):
    """What it may be the plural of."""
    yield w
    if w.endswith("ies") and len(w) > 4:
        yield w[:-3] + "y"
    if re.search("(?:s|x|z|ch|sh|o)es$", w):
        yield w[:-2]
    if w.endswith("ves"):
        yield w[:-3] + "fe"
    if w.endswith("s") and not w.endswith("ss"):
        yield w[:-1]


@functools.lru_cache(4096)
def found(name):
    """The words of ours that are in it, the weirdest first: [(rating, word)]. Where a longer one fits, the ones inside it don't count."""
    have, rows, out, k = ratings(), _flat(name).split(), set(), 0
    while k < len(rows):
        for many in range(min(LONGEST, len(rows) - k), 0, -1):
            before = " ".join(rows[k:k + many - 1])
            if one := next((w for last in _singular(rows[k + many - 1]) if (w := f"{before} {last}".strip()) in have), None):
                out.add((have[one], one))
                k += many
                break
        else:
            k += 1
    return sorted(out, reverse=True)


def weirdness(name, bid=0):
    """From 0 to about 14: its weirdest word, a little for another weird one, and what somebody will pay. On the meter, 10's as far as it goes."""
    some = found(name)
    best = some[0][0] if some else PLAIN
    more = min(.4 * sum(n >= 5 for n, _ in some[1:]), 1.2)
    return best + more + min(max(math.log10(max(bid, 1) / 1000), 0), 3.5)
