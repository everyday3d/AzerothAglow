-- Top-left pixels: [1] marker (magenta) [2] mood color [3] low-health flag (red)
local SIZE = 8

local ZONES = {
  ["Elwynn Forest"] = {0, 180, 40},        ["Durotar"] = {255, 90, 0},
  ["Dun Morogh"] = {120, 200, 255},        ["Teldrassil"] = {120, 0, 200},
  ["Tirisfal Glades"] = {60, 120, 60},     ["Mulgore"] = {90, 200, 60},
  ["Westfall"] = {220, 170, 0},            ["Loch Modan"] = {0, 140, 200},
  ["Darkshore"] = {50, 60, 160},           ["The Barrens"] = {220, 130, 20},
  ["Silverpine Forest"] = {40, 100, 80},   ["Redridge Mountains"] = {200, 60, 30},
  ["Duskwood"] = {70, 30, 120},            ["Wetlands"] = {40, 140, 110},
  ["Ashenvale"] = {100, 40, 180},          ["Stonetalon Mountains"] = {150, 110, 60},
  ["Hillsbrad Foothills"] = {110, 180, 30}, ["Thousand Needles"] = {230, 90, 40},
  ["Desolace"] = {150, 130, 90},           ["Arathi Highlands"] = {130, 160, 40},
  ["Stranglethorn Vale"] = {0, 200, 60},   ["Dustwallow Marsh"] = {70, 110, 40},
  ["Badlands"] = {210, 80, 20},            ["Swamp of Sorrows"] = {60, 130, 70},
  ["Feralas"] = {0, 160, 90},              ["Tanaris"] = {255, 190, 40},
  ["The Hinterlands"] = {30, 170, 70},     ["Searing Gorge"] = {255, 50, 0},
  ["Azshara"] = {255, 120, 40},            ["Felwood"] = {90, 200, 0},
  ["Un'Goro Crater"] = {40, 180, 20},      ["Burning Steppes"] = {255, 40, 0},
  ["Western Plaguelands"] = {160, 120, 30}, ["Eastern Plaguelands"] = {180, 100, 20},
  ["Winterspring"] = {110, 180, 255},      ["Silithus"] = {200, 150, 60},
  ["Moonglade"] = {60, 220, 180},          ["Deadwind Pass"] = {90, 90, 110},
  ["Stormwind City"] = {40, 80, 255},      ["Ironforge"] = {255, 110, 20},
  ["Darnassus"] = {140, 60, 220},          ["Orgrimmar"] = {200, 40, 0},
  ["Thunder Bluff"] = {160, 190, 60},      ["Undercity"] = {60, 200, 40},
}
local DEFAULT = {0, 90, 120}

local root = CreateFrame("Frame", nil, UIParent)
root:SetIgnoreParentScale(true)
root:SetFrameStrata("TOOLTIP")
root:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)

local function block(i)
  local t = root:CreateTexture(nil, "OVERLAY")
  t:SetSize(SIZE, SIZE)
  t:SetPoint("TOPLEFT", (i - 1) * SIZE, 0)
  t:SetColorTexture(1, 1, 1, 1)
  return t
end
local marker, mood, low = block(1), block(2), block(3)
marker:SetVertexColor(1, 0, 1)
low:SetVertexColor(0, 0, 0)

local function rescale()
  local _, h = GetPhysicalScreenSize()
  root:SetScale(768 / h)          -- 1 unit = 1 screen pixel
  root:SetSize(SIZE * 10, SIZE + 28)
end

-- Health is hidden from addons in combat, so the game picks the color itself
local curve = C_CurveUtil.CreateColorCurve()
curve:SetType(Enum.LuaCurveType.Step)
curve:AddPoint(0, CreateColor(1, 0, 0))
curve:AddPoint(0.35, CreateColor(0, 0, 0))

local inCombat, flash, flashId = false, nil, 0

local function paint()
  local c
  if flash then c = flash
  elseif UnitIsDeadOrGhost("player") then c = {60, 0, 0}
  elseif inCombat then c = {255, 0, 0}
  else c = ZONES[GetRealZoneText()] or DEFAULT end
  mood:SetVertexColor(c[1] / 255, c[2] / 255, c[3] / 255)

  if UnitIsDeadOrGhost("player") then
    low:SetVertexColor(0, 0, 0)
  else
    low:SetVertexColor(UnitHealthPercent("player", true, curve):GetRGB())
  end
end

local function doFlash(color, secs)
  flashId = flashId + 1
  local id = flashId
  flash = color
  paint()
  C_Timer.After(secs, function()
    if id == flashId then flash = nil; paint() end
  end)
end

-- True when the chat line says you got a legendary item yourself
local function isMyLegendary(msg)
  if type(msg) ~= "string" or (issecretvalue and issecretvalue(msg)) then return false end
  for _, fmt in ipairs({LOOT_ITEM_SELF, LOOT_ITEM_PUSHED_SELF}) do
    local start = fmt:match("^(.-)%%s")
    if start and msg:find(start, 1, true) == 1 then
      local item = msg:match("|H(item:[%-%d:]+)")
      return item ~= nil and C_Item.GetItemQualityByID(item) == 5
    end
  end
  return false
end

local f = CreateFrame("Frame")
for _, e in ipairs({"PLAYER_ENTERING_WORLD", "UI_SCALE_CHANGED", "DISPLAY_SIZE_CHANGED",
  "PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED", "PLAYER_DEAD", "PLAYER_ALIVE",
  "PLAYER_UNGHOST", "ZONE_CHANGED_NEW_AREA", "PLAYER_LEVEL_UP", "ENCOUNTER_END",
  "CHAT_MSG_LOOT"}) do f:RegisterEvent(e) end
f:RegisterUnitEvent("UNIT_HEALTH", "player")

f:SetScript("OnEvent", function(_, event, ...)
  if event == "PLAYER_REGEN_DISABLED" then inCombat = true
  elseif event == "PLAYER_REGEN_ENABLED" then inCombat = false
  elseif event == "PLAYER_LEVEL_UP" then return doFlash({255, 200, 0}, 4)
  elseif event == "ENCOUNTER_END" then
    local success = select(5, ...)
    if success == 1 then return doFlash({160, 0, 255}, 5) end
  elseif event == "CHAT_MSG_LOOT" then
    if isMyLegendary((...)) then return doFlash({255, 128, 0}, 5) end
  elseif event ~= "UNIT_HEALTH" then
    rescale()
    inCombat = InCombatLockdown()
  end
  paint()
end)

-- The extras. Under the three blocks above:
--   [4] cyan: "the extras are here"   [5] resting / ghost / mounted   [6] alert colour
--   [7] casting (blue), landed (green), interrupted (red)   [8] breath / flying / flight time known
--   [9] gauges on / in a fight / second gauge is mana
-- then five bars 4 pixels high (health, power, cast, breath, flight) whose filled length the script reads off the screen.
-- The bars are the game's own status bars, so hidden combat numbers can be handed to them without being read.
local OPTIONS = {
  { "cast",   "Cast bar: light runs along the strip as you cast" },
  { "breath", "Breath meter: the strip drains while you are underwater" },
  { "gauges", "Health and power gauges: in a fight or when hurt" },
  { "inn",    "Inn fireside: a warm flicker while you rest" },
  { "alerts", "Alerts: whisper, ready check, summon, battleground" },
  { "ghost",  "Ghost mode: pale blue until you are back in your body" },
  { "flight", "Flight paths: a light travels the strip as you fly" },
  { "mount",  "Mount: a chase that speeds up with you" },
  { "target",  "Target health: in a fight, the strip is your enemy's health" },
  { "foecast", "Enemy casting: a purple bar fills while your target casts" },
  { "sweep",   "Fight start and end: a sweep out from the middle" },
  { "aggro",   "Aggro warning: an orange flash when something turns on you in a group" },
}
local WIDE = SIZE * 10

local function on(key)
  return not (AzerothAglowDB and AzerothAglowDB[key] == false)
end

local backing = root:CreateTexture(nil, "BACKGROUND")
backing:SetColorTexture(0, 0, 0, 1)
backing:SetPoint("TOPLEFT", 0, 0)
backing:SetSize(WIDE, SIZE + 28)

local px = {}
for i = 4, 10 do px[i] = block(i); px[i]:SetVertexColor(0, 0, 0) end
px[4]:SetVertexColor(0, 1, 1)

local function bar(row, r, g, b)
  local s = CreateFrame("StatusBar", nil, root)
  s:SetPoint("TOPLEFT", root, "TOPLEFT", 0, -(SIZE + (row - 1) * 4))
  s:SetSize(WIDE, 4)
  s:SetStatusBarTexture("Interface\\Buttons\\WHITE8X8")
  s:SetStatusBarColor(r, g, b)
  s:SetMinMaxValues(0, 1)
  s:SetValue(0)
  return s
end
local health, power = bar(1, 0, 1, 0), bar(2, 0, 0.35, 1)
local castBar, breathBar, flightBar = bar(3, 1, 1, 1), bar(4, 1, 1, 1), bar(5, 1, 1, 1)
local targetBar, foeBar = bar(6, 1, 1, 1), bar(7, 1, 1, 1)

local function secret(v) return issecretvalue and issecretvalue(v) end

-- alerts, one colour at a time
local alertId = 0
local function alert(r, g, b, secs)
  alertId = alertId + 1
  local id = alertId
  px[6]:SetVertexColor(r, g, b)
  C_Timer.After(secs or 6, function() if id == alertId then px[6]:SetVertexColor(0, 0, 0) end end)
end

-- casting
local cast, castId = nil, 0       -- nil, "cast" or "channel"
local function castLook(r, g, b) px[7]:SetVertexColor(r, g, b) end
local function castDone(r, g, b, secs)
  cast = nil
  castId = castId + 1
  local id = castId
  castLook(r, g, b)
  C_Timer.After(secs, function() if id == castId then castLook(0, 0, 0) end end)
end
local function castStart(channel)
  if not on("cast") then return end
  local get = channel and UnitChannelDuration or UnitCastingDuration
  local timed = false
  if get and castBar.SetTimerDuration then
    local ok, timing = pcall(get, "player")
    if ok and timing then timed = pcall(castBar.SetTimerDuration, castBar, timing) end
  end
  if not timed then
    local info = channel and UnitChannelInfo or UnitCastingInfo
    if not info then return end
    local _, _, _, from, to = info("player")
    if not from or secret(from) or secret(to) then return end
    castBar.from, castBar.to = from / 1000, to / 1000
    castBar:SetMinMaxValues(0, 1)
  end
  castBar.timed = timed
  cast = channel and "channel" or "cast"
  castId = castId + 1
  castLook(0, 0, 1)
end

-- breath
local breath = false

-- flights: how long each route took last time, so the light can arrive when you do
local route, flewFrom, flying
if hooksecurefunc and TakeTaxiNode then
  hooksecurefunc("TakeTaxiNode", function(slot)
    local to = TaxiNodeName and TaxiNodeName(slot)
    if to and not secret(to) then route = (GetMinimapZoneText() or "") .. ">" .. to end
  end)
end
local function flightStep()
  local now = UnitOnTaxi and UnitOnTaxi("player") and true or false
  if now and not flying then
    flying, flewFrom = true, GetTime()
  elseif flying and not now then
    if route and AzerothAglowDB then
      AzerothAglowDB.flights = AzerothAglowDB.flights or {}
      AzerothAglowDB.flights[route] = GetTime() - flewFrom
    end
    flying, route = false, nil
  end
  local known = flying and route and AzerothAglowDB and AzerothAglowDB.flights and AzerothAglowDB.flights[route]
  flightBar:SetValue(known and math.min(1, (GetTime() - flewFrom) / known) or 0)
  return flying and on("flight"), known and true or false
end

-- what your target is casting: the game runs the bar from its own timing, so nothing about the spell is read
local foeCasting = false
local function foeStart(channel)
  foeCasting = false
  local get = channel and UnitChannelDuration or UnitCastingDuration
  if not (get and foeBar.SetTimerDuration and UnitCanAttack("player", "target")) then return end
  local ok, timing = pcall(get, "target")
  if ok and timing then foeCasting = pcall(foeBar.SetTimerDuration, foeBar, timing) end
end

-- the start of a fight, and coming out of one alive
local sweepId = 0
local function sweep(value)
  sweepId = sweepId + 1
  local id = sweepId
  px[10].sweep = value
  C_Timer.After(1.2, function() if id == sweepId then px[10].sweep = 0 end end)
end

local function targetStep()
  local foe = false
  if on("target") and inCombat and UnitExists("target") then
    local can, dead = UnitCanAttack("player", "target"), UnitIsDead("target")
    foe = not secret(can) and can and not (not secret(dead) and dead)
  end
  if foe then
    targetBar:SetMinMaxValues(0, UnitHealthMax("target")); targetBar:SetValue(UnitHealth("target"))
  end
  px[10]:SetVertexColor(foe and 1 or 0, (foeCasting and on("foecast")) and 1 or 0, px[10].sweep or 0)
end

local wasGhost = false
local function step()
  local ghost = UnitIsGhost("player") and true or false
  if wasGhost and not ghost and on("ghost") then alert(1, 1, 1, 2) end
  wasGhost = ghost

  local mounted = 0
  if on("mount") and IsMounted() and not (UnitOnTaxi and UnitOnTaxi("player")) then
    local speed = GetUnitSpeed("player")
    if secret(speed) then mounted = 180 else mounted = 128 + math.min(127, math.floor(speed * 6)) end
  end
  px[5]:SetVertexColor((on("inn") and IsResting()) and 1 or 0, (on("ghost") and ghost) and 1 or 0, mounted / 255)

  targetStep()

  if on("gauges") and not UnitIsDeadOrGhost("player") then
    local kind = UnitPowerType("player")
    health:SetMinMaxValues(0, UnitHealthMax("player")); health:SetValue(UnitHealth("player"))
    power:SetMinMaxValues(0, UnitPowerMax("player")); power:SetValue(UnitPower("player"))
    if kind == 1 then power:SetStatusBarColor(1, 0.3, 0)          -- rage
    elseif kind == 3 then power:SetStatusBarColor(1, 0.9, 0)      -- energy
    else power:SetStatusBarColor(0, 0.35, 1) end
    px[9]:SetVertexColor(1, inCombat and 1 or 0, kind == 0 and 1 or 0)
  else
    px[9]:SetVertexColor(0, 0, 0)
  end

  if cast and not castBar.timed then
    local span = castBar.to - castBar.from
    local done = span > 0 and (GetTime() - castBar.from) / span or 1
    castBar:SetValue(cast == "channel" and 1 - done or done)
  end

  if breath and GetMirrorTimerProgress then breathBar:SetValue(GetMirrorTimerProgress("BREATH")) end
  local air, known = flightStep()
  px[8]:SetVertexColor((breath and on("breath")) and 1 or 0, air and 1 or 0, known and 1 or 0)
end
C_Timer.NewTicker(0.05, step)

local queued = {}
local x = CreateFrame("Frame")
for _, e in ipairs({"ADDON_LOADED", "CHAT_MSG_WHISPER", "CHAT_MSG_BN_WHISPER", "READY_CHECK", "CONFIRM_SUMMON",
  "UPDATE_BATTLEFIELD_STATUS", "MIRROR_TIMER_START", "MIRROR_TIMER_STOP"}) do pcall(x.RegisterEvent, x, e) end
for _, e in ipairs({"UNIT_SPELLCAST_START", "UNIT_SPELLCAST_CHANNEL_START", "UNIT_SPELLCAST_STOP",
  "UNIT_SPELLCAST_CHANNEL_STOP", "UNIT_SPELLCAST_SUCCEEDED", "UNIT_SPELLCAST_INTERRUPTED"}) do
  pcall(x.RegisterUnitEvent, x, e, "player")
end
x:SetScript("OnEvent", function(_, event, a, b, c)
  if event == "ADDON_LOADED" then
    if a == "AzerothAglow" then AzerothAglowDB = AzerothAglowDB or {} end
  elseif event == "CHAT_MSG_WHISPER" or event == "CHAT_MSG_BN_WHISPER" then
    if on("alerts") then alert(1, 60 / 255, 160 / 255) end
  elseif event == "READY_CHECK" then
    if on("alerts") then alert(180 / 255, 1, 0, 10) end
  elseif event == "CONFIRM_SUMMON" then
    if on("alerts") then alert(140 / 255, 60 / 255, 1, 10) end
  elseif event == "UPDATE_BATTLEFIELD_STATUS" then
    for i = 1, (GetMaxBattlefieldID and GetMaxBattlefieldID() or 0) do
      local ready = GetBattlefieldStatus(i) == "confirm"
      if ready and not queued[i] and on("alerts") then alert(1, 140 / 255, 0, 10) end
      queued[i] = ready
    end
  elseif event == "MIRROR_TIMER_START" then
    if a == "BREATH" then
      breath = true
      breathBar:SetMinMaxValues(0, c); breathBar:SetValue(b)
    end
  elseif event == "MIRROR_TIMER_STOP" then
    if a == "BREATH" then breath = false end
  elseif event == "UNIT_SPELLCAST_START" then castStart(false)
  elseif event == "UNIT_SPELLCAST_CHANNEL_START" then castStart(true)
  elseif event == "UNIT_SPELLCAST_SUCCEEDED" then
    if cast == "cast" then castDone(0, 1, 0, 0.5) end
  elseif event == "UNIT_SPELLCAST_CHANNEL_STOP" then
    if cast == "channel" then castDone(0, 1, 0, 0.5) end
  elseif event == "UNIT_SPELLCAST_INTERRUPTED" then
    if cast then castDone(1, 0, 0, 0.8) end
  elseif event == "UNIT_SPELLCAST_STOP" then
    if cast == "cast" then cast = nil; castLook(0, 0, 0) end
  end
end)

local y = CreateFrame("Frame")
for _, e in ipairs({"PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED", "PLAYER_TARGET_CHANGED"}) do y:RegisterEvent(e) end
for _, e in ipairs({"UNIT_SPELLCAST_START", "UNIT_SPELLCAST_CHANNEL_START", "UNIT_SPELLCAST_STOP",
  "UNIT_SPELLCAST_CHANNEL_STOP", "UNIT_SPELLCAST_INTERRUPTED"}) do
  pcall(y.RegisterUnitEvent, y, e, "target")
end
y:SetScript("OnEvent", function(_, event)
  if event == "PLAYER_REGEN_DISABLED" then
    if on("sweep") then sweep(1) end
  elseif event == "PLAYER_REGEN_ENABLED" then
    if on("sweep") and not UnitIsDeadOrGhost("player") then sweep(0.5) end
  elseif event == "PLAYER_TARGET_CHANGED" then
    foeStart(false)
    if not foeCasting then foeStart(true) end
  elseif event == "UNIT_SPELLCAST_START" then foeStart(false)
  elseif event == "UNIT_SPELLCAST_CHANNEL_START" then foeStart(true)
  else foeCasting = false end
end)

-- aggro: a flash the moment something turns on you. Alone it always does, so only in a group
local held = false
local z = CreateFrame("Frame")
pcall(z.RegisterUnitEvent, z, "UNIT_THREAT_SITUATION_UPDATE", "player")
z:RegisterEvent("PLAYER_REGEN_ENABLED")
z:SetScript("OnEvent", function(_, event)
  if event == "PLAYER_REGEN_ENABLED" then held = false return end
  local threat = UnitThreatSituation and UnitThreatSituation("player")
  if secret(threat) then return end
  local mine = (threat or 0) >= 2
  if mine and not held and on("aggro") and IsInGroup() then alert(1, 90 / 255, 0, 1.5) end
  held = mine
end)

-- /wled: the options window, laid out like BoxerUI's: headings, and a switch for each thing with what it does under it
local window
local GROUPS = { -- column, heading, the options under it
  { 1, "In a fight", { "cast", "gauges", "target", "foecast", "sweep", "aggro" } },
  { 2, "Out in the world", { "flight", "mount", "breath", "ghost" } },
  { 2, "Around town", { "inn", "alerts" } },
}

local function options()
  if window then window:SetShown(not window:IsShown()) return end
  local c = BoxerUIAccent or { 0.31, 0.82, 0.77 } -- BoxerUI's theme where it is installed
  local function paintIn(parent, layer, r, g, b, a)
    local t = parent:CreateTexture(nil, layer)
    t:SetColorTexture(r, g, b, a)
    return t
  end
  local function words(parent, font, text, x, y, width)
    local f = parent:CreateFontString(nil, "OVERLAY", font)
    f:SetPoint("TOPLEFT", x, y)
    if width then f:SetWidth(width); f:SetJustifyH("LEFT"); f:SetJustifyV("TOP") end
    f:SetText(text)
    return f
  end

  window = CreateFrame("Frame", "AzerothAglowOptions", UIParent)
  window:SetSize(800, 542)
  window:SetPoint("CENTER")
  window:SetFrameStrata("DIALOG")
  window:EnableMouse(true)
  window:SetMovable(true)
  window:SetClampedToScreen(true)
  window:RegisterForDrag("LeftButton")
  window:SetScript("OnDragStart", window.StartMoving)
  window:SetScript("OnDragStop", window.StopMovingOrSizing)
  if UISpecialFrames then local n, sc = "AzerothAglowOptions", securecallfunction or function(fn, ...) return fn(...) end; if _G[n] then sc(rawset, _G, n, _G[n]) end; sc(table.insert, UISpecialFrames, n) end -- so Esc closes it without tainting
  paintIn(window, "BACKGROUND", c[1], c[2], c[3], 0.8):SetAllPoints()
  local bg = paintIn(window, "BORDER", 0.04, 0.045, 0.065, 0.98)
  bg:SetPoint("TOPLEFT", 1, -1); bg:SetPoint("BOTTOMRIGHT", -1, 1)

  local head = paintIn(window, "ARTWORK", c[1], c[2], c[3], 0.10)
  head:SetPoint("TOPLEFT", 1, -1); head:SetPoint("TOPRIGHT", -1, -1); head:SetHeight(72)
  for i, s in ipairs({ { 10, 200, 0.22 }, { 24, 140, 0.16 }, { 38, 180, 0.11 }, { 52, 100, 0.08 }, { 64, 150, 0.05 } }) do
    local stripe = paintIn(window, "ARTWORK", c[1], c[2], c[3], s[3])
    stripe:SetPoint("TOPRIGHT", -46 - i * 9, -s[1]); stripe:SetSize(s[2], 3)
  end
  local edge = paintIn(window, "ARTWORK", c[1], c[2], c[3], 1)
  edge:SetPoint("TOPLEFT", 1, -1); edge:SetSize(4, 72)
  local icon = window:CreateTexture(nil, "OVERLAY")
  icon:SetSize(48, 48); icon:SetPoint("TOPLEFT", 16, -12)
  icon:SetTexture("Interface\\Icons\\Spell_Fire_MasterOfElements")
  icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
  words(window, "GameFontNormalHuge", "Azeroth Aglow", 76, -16):SetTextColor(c[1], c[2], c[3])
  words(window, "GameFontHighlightSmall", "What the light strip does while you play.", 76, -46)
  local rule = paintIn(window, "ARTWORK", c[1], c[2], c[3], 0.5)
  rule:SetPoint("TOPLEFT", 1, -73); rule:SetPoint("TOPRIGHT", -1, -73); rule:SetHeight(1)

  local close = CreateFrame("Button", nil, window)
  close:SetSize(24, 24); close:SetPoint("TOPRIGHT", -12, -12)
  paintIn(close, "BACKGROUND", 0, 0, 0, 0.45):SetAllPoints()
  paintIn(close, "HIGHLIGHT", 0.9, 0.25, 0.25, 0.5):SetAllPoints()
  local cross = close:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
  cross:SetPoint("CENTER"); cross:SetText("X")
  close:SetScript("OnClick", function() window:Hide() end)

  local text = {}
  for _, o in ipairs(OPTIONS) do text[o[1]] = o[2] end
  local at = { -88, -88 }
  for _, group in ipairs(GROUPS) do
    local col, x = group[1], 16 + (group[1] - 1) * 392
    local title = words(window, "GameFontNormal", group[2], x, at[col])
    title:SetTextColor(c[1], c[2], c[3])
    local line = paintIn(window, "ARTWORK", c[1], c[2], c[3], 0.25)
    line:SetPoint("LEFT", title, "RIGHT", 8, 0); line:SetPoint("RIGHT", window, "TOPLEFT", x + 376, 0); line:SetHeight(1)
    at[col] = at[col] - 24
    for _, key in ipairs(group[3]) do
      local name, what = text[key]:match("^(.-): (.+)$")
      local row = CreateFrame("Button", nil, window)
      row:SetSize(376, 52); row:SetPoint("TOPLEFT", x, at[col])
      paintIn(row, "BACKGROUND", 1, 1, 1, 0.04):SetAllPoints()
      paintIn(row, "HIGHLIGHT", c[1], c[2], c[3], 0.10):SetAllPoints()
      words(row, "GameFontHighlight", name, 10, -8)
      words(row, "GameFontDisableSmall", what:sub(1, 1):upper() .. what:sub(2), 10, -25, 300)
      local track = paintIn(row, "ARTWORK", 1, 1, 1, 0.15)
      track:SetSize(40, 18); track:SetPoint("RIGHT", -10, 0)
      local knob = paintIn(row, "OVERLAY", 0.92, 0.94, 0.96, 1)
      knob:SetSize(14, 14)
      local function draw()
        local lit = on(key)
        if lit then track:SetColorTexture(c[1], c[2], c[3], 0.85) else track:SetColorTexture(1, 1, 1, 0.15) end
        knob:ClearAllPoints()
        if lit then knob:SetPoint("RIGHT", track, "RIGHT", -2, 0) else knob:SetPoint("LEFT", track, "LEFT", 2, 0) end
      end
      row:SetScript("OnClick", function()
        AzerothAglowDB = AzerothAglowDB or {}
        AzerothAglowDB[key] = not on(key)
        draw()
      end)
      draw()
      at[col] = at[col] - 56
    end
    at[col] = at[col] - 8
  end

  local test = CreateFrame("Button", nil, window)
  test:SetSize(160, 28); test:SetPoint("BOTTOMRIGHT", -16, 14)
  paintIn(test, "BACKGROUND", c[1], c[2], c[3], 0.22):SetAllPoints()
  paintIn(test, "HIGHLIGHT", c[1], c[2], c[3], 0.2):SetAllPoints()
  local label = test:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
  label:SetPoint("CENTER"); label:SetText("Test the strip")
  test:SetScript("OnClick", function() doFlash({ 0, 255, 0 }, 5) end)
  words(window, "GameFontDisableSmall", "The test turns the strip green for five seconds (/wled test).", 16, -516)
end

SLASH_AZEROTHAGLOW1 = "/wled"
SlashCmdList.AZEROTHAGLOW = function(msg)
  if msg and msg:lower():match("test") then doFlash({0, 255, 0}, 5) else options() end
end
