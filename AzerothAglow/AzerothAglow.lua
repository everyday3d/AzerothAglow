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
  root:SetSize(SIZE * 3, SIZE)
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

SLASH_AZEROTHAGLOW1 = "/wled"
SlashCmdList.AZEROTHAGLOW = function() doFlash({0, 255, 0}, 5) end
