// Central sanitiser for every LLM / script-JSON enum in autoshorts.
// JS mirror of pipeline/enums.py -- keep the two in sync.
// Why: run #84 crashed with KeyError 'storm_h' (amb_level[b.amb]) because the
// LLM invented an enum value. Unknown values must fall back, never crash.
// Every helper normalises case/whitespace/'-'/spaces, maps obvious aliases
// (storm_h -> storm, heavy_rain -> rain_h, close_up_a -> cuA) and returns a
// default for unknown/non-string input. No helper throws on bad input.
export const normKey=v=>typeof v==='string'?v.trim().toLowerCase().replace(/[\s\-]+/g,'_').replace(/^_+|_+$/g,''):'';
const table=(canonical,aliases)=>{const t={};for(const c of canonical)t[normKey(c)]=c;
  for(const [a,target] of Object.entries(aliases||{}))t[normKey(a)]=target;return t};
export const normEnum=(v,canonical,def,aliases)=>{const t=table(canonical,aliases);
  const k=normKey(v);return Object.prototype.hasOwnProperty.call(t,k)?t[k]:def};
const TABLES={};
TABLES.AMB=table(["none", "rain_l", "rain_h", "storm"],{"storm_h": "storm", "storm_heavy": "storm", "heavy_storm": "storm", "thunderstorm": "storm", "stormy": "storm", "storm_l": "storm", "rain_light": "rain_l", "light_rain": "rain_l", "drizzle": "rain_l", "rain": "rain_l", "rainy": "rain_l", "shower": "rain_l", "rain_heavy": "rain_h", "heavy_rain": "rain_h", "downpour": "rain_h", "pouring": "rain_h", "rain_m": "rain_h", "medium_rain": "rain_h", "silent": "none", "silence": "none", "quiet": "none", "off": "none", "no_rain": "none", "dry": "none", "ambience": "none", "ambient": "none"});
TABLES.MUSIC=table(["sunny", "quirky", "lull", "tense", "rainy", "warm", "epic", "hold", "none"],{"happy": "sunny", "cheerful": "sunny", "bright": "sunny", "upbeat": "sunny", "day": "sunny", "funny": "quirky", "comedy": "quirky", "playful": "quirky", "silly": "quirky", "whimsical": "quirky", "sad": "lull", "soft": "lull", "calm": "lull", "sleepy": "lull", "gentle": "lull", "melancholy": "lull", "lullaby": "lull", "suspense": "tense", "scary": "tense", "dark": "tense", "horror": "tense", "anxious": "tense", "tension": "tense", "rain": "rainy", "storm": "rainy", "gloomy": "rainy", "romantic": "warm", "love": "warm", "emotional": "warm", "heartwarming": "warm", "cozy": "warm", "hopeful": "warm", "heroic": "epic", "dramatic": "epic", "climax": "epic", "intense": "epic", "grand": "epic", "triumphant": "epic", "pause": "hold", "held": "hold", "drone": "hold", "silent": "none", "silence": "none", "off": "none", "no_music": "none"});
TABLES.SFX=table(["drop", "cloudpop", "umb_open", "umb_close", "chime", "whoosh", "scratch", "heartbeat", "thunder", "boom", "riser"],{"water_drop": "drop", "rain_drop": "drop", "drip": "drop", "pop": "cloudpop", "cloud_pop": "cloudpop", "puff": "cloudpop", "umbrella_open": "umb_open", "open_umbrella": "umb_open", "umbrella": "umb_open", "umb": "umb_open", "umbrella_close": "umb_close", "close_umbrella": "umb_close", "umbclose": "umb_close", "bell": "chime", "ding": "chime", "sparkle": "chime", "twinkle": "chime", "magic": "chime", "swoosh": "whoosh", "swish": "whoosh", "wind": "whoosh", "record_scratch": "scratch", "screech": "scratch", "heart_beat": "heartbeat", "heart": "heartbeat", "pulse": "heartbeat", "lightning": "thunder", "thunderclap": "thunder", "storm": "thunder", "explosion": "boom", "bang": "boom", "crash": "boom", "impact": "boom", "rise": "riser", "buildup": "riser", "build_up": "riser", "swell": "riser"});
TABLES.VOICE=table(["n", "m", "t"],{"narrator": "n", "male": "n", "man": "n", "hero": "n", "golu": "n", "a": "n", "kai": "n", "boy": "n", "female": "m", "woman": "m", "mom": "m", "mother": "m", "b": "m", "girl": "m", "wife": "m", "aunty": "m", "auntie": "m", "teacher": "t", "second": "t", "c": "t", "other": "t"});
TABLES.MOOD=table(["day", "dusk", "night", "rainnight", "storm", "stormdusk", "class"],{"daytime": "day", "morning": "day", "afternoon": "day", "sunny": "day", "evening": "dusk", "sunset": "dusk", "golden_hour": "dusk", "twilight": "dusk", "midnight": "night", "dark": "night", "nighttime": "night", "rain_night": "rainnight", "rainy_night": "rainnight", "rain": "rainnight", "rainy": "rainnight", "stormy": "storm", "thunderstorm": "storm", "storm_h": "storm", "storm_dusk": "stormdusk", "storm_evening": "stormdusk", "classroom": "class", "indoor": "class", "indoors": "class", "school": "class"});
TABLES.SET3=table(["square", "class", "bed", "street", "tower", "forest", "rooftop", "beach"],{"plaza": "square", "town_square": "square", "town": "square", "market": "square", "park": "forest", "garden": "forest", "classroom": "class", "school": "class", "office": "class", "bedroom": "bed", "home": "bed", "house": "bed", "room": "bed", "shop": "square", "temple": "square", "village": "square", "road": "street", "alley": "street", "lane": "street", "clock_tower": "tower", "castle": "tower", "woods": "forest", "jungle": "forest", "roof": "rooftop", "terrace": "rooftop", "sea": "beach", "ocean": "beach", "shore": "beach", "lake": "beach"});
TABLES.SET2=table(["shop", "street", "home", "class", "park", "temple", "rooftop", "office", "village", "market"],{"store": "shop", "dukaan": "shop", "stall": "shop", "square": "market", "road": "street", "alley": "street", "lane": "street", "house": "home", "bedroom": "home", "room": "home", "bed": "home", "classroom": "class", "school": "class", "garden": "park", "forest": "park", "beach": "park", "mandir": "temple", "tower": "temple", "roof": "rooftop", "terrace": "rooftop", "workplace": "office", "gaon": "village", "bazaar": "market", "bazar": "market"});
TABLES.CAM3=table(["wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA", "medB", "lowA", "lowB", "sideA", "sideB", "up", "two", "twoB"],{"establishing": "wide", "long": "wide", "full": "wide", "ws": "wide", "overhead": "high", "top": "high", "aerial": "high", "bird": "high", "profile": "side", "closeup_a": "cuA", "close_up_a": "cuA", "cu_a": "cuA", "closeup": "cuA", "close_up": "cuA", "cu": "cuA", "closeup_b": "cuB", "close_up_b": "cuB", "cu_b": "cuB", "push_a": "pushA", "push_in_a": "pushA", "push": "pushA", "push_b": "pushB", "push_in_b": "pushB", "medium_a": "medA", "med_a": "medA", "medium": "medA", "ms": "medA", "medium_b": "medB", "med_b": "medB", "low_a": "lowA", "low_angle_a": "lowA", "low": "lowA", "low_b": "lowB", "low_angle_b": "lowB", "side_a": "sideA", "side_b": "sideB", "two_shot": "two", "twoshot": "two", "two_b": "twoB", "low_angle": "lowA", "worm": "up", "looking_up": "up"});
TABLES.CAM2=table(["wide", "two", "twoB", "medA", "medB", "cuA", "cuB", "pushA", "pushB", "side", "sideA", "sideB", "lowA", "lowB", "high", "up"],{"establishing": "wide", "long": "wide", "full": "wide", "ws": "wide", "overhead": "high", "top": "high", "aerial": "high", "bird": "high", "profile": "side", "closeup_a": "cuA", "close_up_a": "cuA", "cu_a": "cuA", "closeup": "cuA", "close_up": "cuA", "cu": "cuA", "closeup_b": "cuB", "close_up_b": "cuB", "cu_b": "cuB", "push_a": "pushA", "push_in_a": "pushA", "push": "pushA", "push_b": "pushB", "push_in_b": "pushB", "medium_a": "medA", "med_a": "medA", "medium": "medA", "ms": "medA", "medium_b": "medB", "med_b": "medB", "low_a": "lowA", "low_angle_a": "lowA", "low": "lowA", "low_b": "lowB", "low_angle_b": "lowB", "side_a": "sideA", "side_b": "sideB", "two_shot": "two", "twoshot": "two", "two_b": "twoB", "low_angle": "lowA", "worm": "up", "looking_up": "up"});
TABLES.POSE3=table(["idle", "talk", "walk", "sit", "shrug", "point", "up", "cover", "cross", "wipe", "wave", "hold", "palm", "think", "run", "lie", "bedsit", "sit_talk", "arms_out"],{"standing": "idle", "stand": "idle", "neutral": "idle", "speaking": "talk", "talking": "talk", "walking": "walk", "running": "run", "sitting": "sit", "seated": "sit", "pointing": "point", "arms_up": "up", "celebrate": "up", "cheer": "up", "raise_hands": "up", "hands_up": "up", "cover_face": "cover", "face_cover": "cover", "hide": "cover", "crossed_arms": "cross", "arms_crossed": "cross", "folded": "cross", "waving": "wave", "thinking": "think", "holding": "hold", "facepalm": "palm", "stop": "palm", "beg": "palm", "hands_on_hips": "hips", "hip": "hips", "akimbo": "hips", "lying": "lie", "sleep": "lie", "sleeping": "lie", "armsout": "arms_out", "spread": "arms_out", "jump": "up", "dance": "wave", "bow": "shrug", "clap": "wave", "cry": "wipe", "laugh": "talk", "shout": "point", "hug": "arms_out"});
TABLES.POSE2=table(["idle", "talk", "point", "up", "shrug", "palm", "hold", "wave", "think", "cover", "cross", "hips", "wipe", "walk", "run", "sit"],{"standing": "idle", "stand": "idle", "neutral": "idle", "speaking": "talk", "talking": "talk", "walking": "walk", "running": "run", "sitting": "sit", "seated": "sit", "pointing": "point", "arms_up": "up", "celebrate": "up", "cheer": "up", "raise_hands": "up", "hands_up": "up", "cover_face": "cover", "face_cover": "cover", "hide": "cover", "crossed_arms": "cross", "arms_crossed": "cross", "folded": "cross", "waving": "wave", "thinking": "think", "holding": "hold", "facepalm": "palm", "stop": "palm", "beg": "palm", "hands_on_hips": "hips", "hip": "hips", "akimbo": "hips", "lying": "lie", "sleep": "lie", "sleeping": "lie", "armsout": "arms_out", "spread": "arms_out", "jump": "up", "dance": "wave", "bow": "shrug", "clap": "wave", "cry": "wipe", "laugh": "talk", "shout": "point", "hug": "arms_out"});
TABLES.EXPR=table(["neutral", "smile", "happy", "sad", "worry", "nervous", "shock", "angry", "determined", "smug", "deadpan", "soft", "wink", "love", "think", "grin", "stiff", "stare"],{"joyful": "happy", "joy": "happy", "happiness": "happy", "excited": "happy", "laugh": "happy", "laughing": "happy", "smiling": "smile", "pleased": "smile", "crying": "sad", "cry": "sad", "unhappy": "sad", "depressed": "sad", "worried": "worry", "anxious": "nervous", "anxiety": "nervous", "fear": "worry", "scared": "worry", "afraid": "worry", "shocked": "shock", "surprised": "shock", "surprise": "shock", "amazed": "shock", "stunned": "shock", "anger": "angry", "mad": "angry", "furious": "angry", "confident": "determined", "brave": "determined", "proud": "smug", "sly": "smug", "blank": "deadpan", "bored": "deadpan", "serious": "deadpan", "calm": "soft", "gentle": "soft", "kind": "soft", "winking": "wink", "in_love": "love", "hearts": "love", "thinking": "think", "confused": "think", "curious": "think", "grinning": "grin", "staring": "stare", "tense": "stiff"});
TABLES.TELL=table(["rain", "rainbow", "hearts", "stars", "notes", "bubbles", "coins", "marbles", "sparkles", "leaves", "snow", "confetti", "anger", "question", "exclaim"],{"heart": "hearts", "love": "hearts", "star": "stars", "music": "notes", "music_notes": "notes", "note": "notes", "bubble": "bubbles", "coin": "coins", "money": "coins", "marble": "marbles", "sparkle": "sparkles", "glitter": "sparkles", "leaf": "leaves", "petals": "leaves", "snowfall": "snow", "angry": "anger", "steam": "anger", "question_mark": "question", "exclamation": "exclaim", "exclamation_mark": "exclaim", "cloud": "rain", "storm": "rain", "celebration": "confetti", "party": "confetti"});
TABLES.PROP=table(["cake", "book", "phone", "ball", "gift", "trophy", "laddoo", "pizza", "paper", "bat", "kite", "balloon", "dog", "cat", "chest", "money", "umbrella", "camera", "samosa", "tea", "key", "bell", "cow", "flower"],{"mobile": "phone", "smartphone": "phone", "cellphone": "phone", "football": "ball", "soccer": "ball", "cricket_ball": "ball", "present": "gift", "cup": "trophy", "medal": "trophy", "laddu": "laddoo", "ladoo": "laddoo", "sweet": "laddoo", "note": "paper", "letter": "paper", "document": "paper", "cricket_bat": "bat", "cash": "money", "rupees": "money", "coin": "money", "coins": "money", "wallet": "money", "chai": "tea", "cup_of_tea": "tea", "puppy": "dog", "kitten": "cat", "box": "chest", "birthday_cake": "cake", "rose": "flower", "flowers": "flower"});
TABLES.AMBIENT=table(["snow", "leaves", "sparkles", "bubbles"],{"snowfall": "snow", "leaf": "leaves", "petals": "leaves", "sparkle": "sparkles", "glitter": "sparkles", "bubble": "bubbles", "stars": "sparkles", "rain": "bubbles", "confetti": "sparkles", "hearts": "sparkles", "notes": "sparkles"});
TABLES.WHO=table(["A", "B", "C", "extras", "all", "scene", "students"],{"a": "A", "kai": "A", "hero": "A", "narrator": "A", "golu": "A", "b": "B", "mom": "B", "mother": "B", "friend": "B", "c": "C", "teacher": "C", "crowd": "extras", "extra": "extras", "townspeople": "extras", "everyone": "all", "both": "all"});
TABLES.SPEAK=table(["A", "B", "C"],{"a": "A", "kai": "A", "hero": "A", "narrator": "A", "golu": "A", "b": "B", "mom": "B", "mother": "B", "friend": "B", "c": "C", "teacher": "C", "crowd": "extras", "extra": "extras", "townspeople": "extras", "everyone": "all", "both": "all"});
TABLES.WHERE=table(["hand", "ground"],{"held": "hand", "holding": "hand", "floor": "ground", "down": "ground"});
TABLES.HAIR3=table(["spiky", "cap", "ponytail", "long", "bun", "tuft"],{"spikes": "spiky", "mohawk": "spiky", "hat": "cap", "pony_tail": "ponytail", "pigtail": "ponytail", "braid": "long", "straight": "long", "wavy": "long", "topknot": "bun", "pagdi": "turban", "police_cap": "copcap", "cop_cap": "copcap", "grey": "white", "gray": "white", "old": "white", "no_hair": "bald", "shaved": "bald", "afro": "curly", "curls": "curly", "crew": "short", "buzz": "short"});
TABLES.HAIR2=table(["short", "long", "bun", "cap", "turban", "tuft", "curly", "white", "bald", "copcap", "quiff", "baldside"],{"spikes": "spiky", "mohawk": "spiky", "hat": "cap", "pony_tail": "ponytail", "pigtail": "ponytail", "braid": "long", "straight": "long", "wavy": "long", "topknot": "bun", "pagdi": "turban", "police_cap": "copcap", "cop_cap": "copcap", "grey": "white", "gray": "white", "old": "white", "no_hair": "bald", "shaved": "bald", "afro": "curly", "curls": "curly", "crew": "short", "buzz": "short"});
TABLES.OUTFIT=table(["shirt", "kurta", "saree", "tshirt", "uniform", "suit", "dress"],{"t_shirt": "tshirt", "tee": "tshirt", "sari": "saree", "school_uniform": "uniform", "blazer": "suit", "coat": "suit", "gown": "dress", "frock": "dress", "kurti": "kurta", "pajama": "kurta", "pyjama": "kurta", "vest": "shirt"});
TABLES.LANG=table(["en", "hi"],{"english": "en", "hindi": "hi", "hinglish": "hi", "devanagari": "hi"});
TABLES.STYLE=table(["3d", "2d"],{"3_d": "3d", "three_d": "3d", "roblox": "3d", "2_d": "2d", "two_d": "2d", "flat": "2d", "cartoon": "2d", "golu": "2d"});

const pick=(name,v,def)=>{const t=TABLES[name],k=normKey(v);
  return Object.prototype.hasOwnProperty.call(t,k)?t[k]:def};
export const normAmb=(v,def='none')=>pick('AMB',v,def);
export const normMusic=(v,def='sunny')=>pick('MUSIC',v,def);
export const normSfx=(v,def=null)=>pick('SFX',v,def);
export const normVoice=(v,def='n')=>pick('VOICE',v,def);
export const normMood=(v,def=null)=>pick('MOOD',v,def);
export const normStyle=(v,def='3d')=>pick('STYLE',v,def);
export const normSet=(v,style='3d',def)=>normStyle(style)==='2d'
  ?pick('SET2',v,def||'park'):pick('SET3',v,def||'square');
export const normCam=(v,style='3d',def='wide')=>
  pick(normStyle(style)==='2d'?'CAM2':'CAM3',v,def);
export const normPose=(v,style='3d',def=null)=>
  pick(normStyle(style)==='2d'?'POSE2':'POSE3',v,def);
export const normExpr=(v,def=null)=>pick('EXPR',v,def);
export const normTellKind=(v,def=null)=>pick('TELL',v,def);
export const normPropKind=(v,def=null)=>pick('PROP',v,def);
export const normAmbient=(v,def=null)=>pick('AMBIENT',v,def);
export const normWho=(v,def='A')=>pick('WHO',v,def);
export const normSpeak=(v,def=null)=>pick('SPEAK',v,def);
export const normWhere=(v,def='hand')=>pick('WHERE',v,def);
const HAIR_SETS={'2d':new Set(['short','long','bun','cap','turban','tuft','curly','white','bald','copcap','quiff','baldside']),
 '3d':new Set(['spiky','cap','ponytail','long','bun','tuft'])};
export const normHair=(v,style='3d',def=null)=>{const st=normStyle(style);
  const got=pick(st==='2d'?'HAIR2':'HAIR3',v,null);
  return got&&HAIR_SETS[st].has(got)?got:def};
export const normOutfit=(v,def=null)=>pick('OUTFIT',v,def);
export const normCharStyle=(v,def=null)=>normKey(v)==='golu'||normKey(v)==='golu_bhaiyaa'?'golu':def;
export const normLang=(v,def='en')=>pick('LANG',v,def);
export const normFx=(v,def=null)=>normKey(v)==='finale'?'finale':def;
// Sanitise one script beat in place (mirrors pipeline/enums.sanitize_beat).
export function sanitizeBeat(b,style='3d'){
  if(!b||typeof b!=='object')return b;style=normStyle(style);
  b.voice=normVoice(b.voice);b.set=normSet(b.set,style);b.cam=normCam(b.cam,style);
  b.amb=normAmb(b.amb);b.music=normMusic(b.music);
  const mood=normMood(b.mood);if(mood)b.mood=mood;else delete b.mood;
  const amb=normAmbient(b.ambient);if(amb)b.ambient=amb;else delete b.ambient;
  const sp=normSpeak(b.speak);if(sp)b.speak=sp;else delete b.speak;
  const xe=normExpr(b.xe);if(xe)b.xe=xe;else delete b.xe;
  if(typeof b.fx==='string'){const f=normFx(b.fx);if(f)b.fx=f;else delete b.fx}
  for(const k of['A','B','C']){const v=b[k];if(v&&typeof v==='object'){
    const p=normPose(v.pose,style);if(p)v.pose=p;else delete v.pose;
    const e=normExpr(v.e);if(e)v.e=e;else delete v.e}}
  if(b.tell!=null){const items=Array.isArray(b.tell)?b.tell:[b.tell];const kept=[];
    for(const t of items){if(!t||typeof t!=='object')continue;
      t.kind=normTellKind(t.kind,'rain');t.who=normWho(t.who);kept.push(t)}
    if(kept.length)b.tell=kept;else delete b.tell}
  if(b.prop!=null){const kind=b.prop&&typeof b.prop==='object'?normPropKind(b.prop.kind):null;
    if(kind){b.prop.kind=kind;b.prop.who=normWho(b.prop.who);
      if(!['A','B','C'].includes(b.prop.who))b.prop.who='A';
      b.prop.where=normWhere(b.prop.where)}else delete b.prop}
  return b}
export function sanitizeCharacters(chars,style='3d'){
  if(!chars||typeof chars!=='object')return chars;style=normStyle(style);
  for(const ch of Object.values(chars)){if(!ch||typeof ch!=='object')continue;
    const h=normHair(ch.hair,style);if(h)ch.hair=h;else delete ch.hair;
    const o=normOutfit(ch.outfit);if(o)ch.outfit=o;else delete ch.outfit;
    const s=normCharStyle(ch.style);if(s)ch.style=s;else delete ch.style}
  return chars}

