"""Exercise objective completion with the real behavior and lightweight engine stubs."""
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
module = root / "BannerlordTwitch/BLTAdoptAHero"
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
source = Path(sys.argv[2]) if len(sys.argv) > 2 else module / "Behaviors/StreamObjectivesBehavior.cs"
behavior = source.read_text(encoding="utf-8-sig")
methods = behavior[behavior.index("        private void Changed()"):behavior.index("        private bool Enabled(")]
methods += behavior[behavior.index("        private static string ProgressText("):behavior.index("        private static void Publish(")]
shutil.copyfile(module / "Util/StreamObjectivePolicy.cs", out / "StreamObjectivePolicy.cs")
(out / "Test.csproj").write_text(
    '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
    '<TargetFramework>net9.0</TargetFramework><NuGetAudit>false</NuGetAudit>'
    '</PropertyGroup></Project>', encoding="utf-8")
(out / "Program.cs").write_text("""
using System;
using System.Collections.Generic;
using System.Linq;
using BLTAdoptAHero.Util;

sealed class Hero { public bool IsDead; public int Gold, XP; }
sealed class BLTAdoptAHeroCampaignBehavior
{
    public static BLTAdoptAHeroCampaignBehavior Current = new();
    public Dictionary<string, Hero> Heroes = new();
    public Hero GetAdoptedHero(string owner) => Heroes.GetValueOrDefault(owner);
    public void ChangeHeroGold(Hero hero, int gold) => hero.Gold += gold;
}
enum SkillsEnum { All }
static class SkillXP
{
    public static void ImproveSkill(Hero hero, int xp, SkillsEnum skills, bool auto) => hero.XP += xp;
}
static class CampaignTime { public static string Now => "day 12"; }
static class Log
{
    public static List<string> Events = new();
    public static void LogFeedEvent(string message) => Events.Add(message);
}
sealed class Config
{
    public bool StreamObjectivesMilestones = true;
    public int StreamObjectivesHistorySize = 1;
}
static class BLTAdoptAHeroModule { public static Config EventConfig = new(); }

sealed class Test
{
    private StreamObjectiveState active = new() { Target = 2, GoldReward = 500, XPReward = 250 };
    private readonly List<StreamObjectiveState> history = new();
    public StreamObjectiveState Active => active?.Status == StreamObjectiveStatus.Active ? active : null;
    private StreamObjectiveStatus? lastPublished;
    private int publishes;
    private void Publish() { publishes++; lastPublished = active?.Status; }
COMPLETION
    private static void Check(bool success, string message)
    {
        if (!success) throw new Exception(message);
    }

    public static void Main()
    {
        var test = new Test();
        var live = new Hero();
        var dead = new Hero { IsDead = true };
        BLTAdoptAHeroCampaignBehavior.Current.Heroes.Add("live", live);
        BLTAdoptAHeroCampaignBehavior.Current.Heroes.Add("dead", dead);
        var objective = test.Active;
        StreamObjectivePolicy.AddProgress(objective, "kill-1", "live", "h1", "Live");
        test.Changed();
        Check(test.Active == objective && live.Gold == 0, "Progress below the target does not pay out");
        StreamObjectivePolicy.AddContributor(objective, "dead", "h2", "Dead");
        StreamObjectivePolicy.AddContributor(objective, "missing", "h3", "Missing");
        StreamObjectivePolicy.AddProgress(objective, "kill-2", "live", "h1", "Live");
        test.Changed();
        Check(test.Active == null && objective.Status == StreamObjectiveStatus.Completed, "Final kill completes objective");
        Check(objective.FinishedAt == CampaignTime.Now && objective.RewardsGranted, "Completion state is recorded");
        Check(live.Gold == 500 && live.XP == 250 && dead.Gold == 0 && dead.XP == 0, "Only eligible contributors get rewards");
        Check(test.history.Single() == objective, "The completed objective is stored in history");
        Check(test.publishes == 2 && test.lastPublished == StreamObjectiveStatus.Completed, "Overlay sees completion once");
        Check(Log.Events.Last().Contains("1 contributors"), "Completion announces the paid contributor count");
        test.Complete();
        Check(live.Gold == 500 && live.XP == 250 && test.history.Count == 1, "Completion is not paid twice");
        Console.WriteLine("PASS objective completion, rewards, history and overlay state");
    }
}
""".replace("COMPLETION", methods), encoding="utf-8")
subprocess.run(["dotnet", "run", "--project", str(out / "Test.csproj")], check=True)
