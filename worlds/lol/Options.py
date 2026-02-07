from dataclasses import dataclass, asdict

from Options import Choice, Range, Option, Toggle, DeathLink, DefaultOnToggle, OptionSet, PerGameCommonOptions

from .Data import champions



class RequiredLPPercentage(Range):
    """
    What percentage of total LP available do you need to collect to win?
    """
    default = 50
    range_start = 30
    range_end = 100
    display_name = "Required LP Percentage"

class CheckMode(Choice):
    """
    Which checks are used in the item pool.
    """
    display_name = "Check Mode"
    option_objectives = 0
    option_victories = 1
    option_champion_victories = 2
    default = 1

class VictoryChecks(Range):
    """
    Number of victory checks available when Check Mode is victories.
    """
    default = 20
    range_start = 1
    range_end = 200
    display_name = "Victory Checks"

class Champions(OptionSet):
    """
    Which champions are possibly included in the item pool?
    Leave empty to use all champions.
    """
    display_name = "Champions"
    valid_keys = [champions[champion_id]["name"] for champion_id in champions]
    default = set()

class ExcludeChampions(OptionSet):
    """
    Which champions should be excluded from the item pool?
    """
    display_name = "Exclude Champions"
    valid_keys = [champions[champion_id]["name"] for champion_id in champions]
    default = set()

class RequiredCreepScore(Range):
    """
    Required CS to complete CS checks
    """
    default = 100
    range_start = 50
    range_end = 400
    display_name = "Required Creep Score"

class RequiredVisionScore(Range):
    """
    Required VS to complete VS checks
    """
    default = 30
    range_start = 10
    range_end = 100
    display_name = "Required Vison Score"

class RequiredKills(Range):
    """
    Required Kills to complete Kill checks
    """
    default = 3
    range_start = 1
    range_end = 15
    display_name = "Required Kills"

class RequiredAssists(Range):
    """
    Required Assists to complete Assist checks
    """
    default = 5
    range_start = 3
    range_end = 30
    display_name = "Required Assists"

class StartingChampions(Range):
    """
    Number of champions in your starting inventory
    """
    default = 3
    range_start = 1
    range_end = 5
    display_name = "Starting Champions"

class ChampionSubsetCount(Range):
    """
    Number of champions to randomly select for the item pool of those listed provided.
    """
    default = 20
    range_start = 1
    range_end = 200
    display_name = "Champion Subset Count"

@dataclass
class LOLOptions(PerGameCommonOptions):
    check_mode: CheckMode
    victory_checks: VictoryChecks
    champions: Champions
    exclude_champions: ExcludeChampions
    required_creep_score: RequiredCreepScore
    required_vision_score: RequiredVisionScore
    required_kills: RequiredKills
    required_assists: RequiredAssists
    required_lp: RequiredLPPercentage
    starting_champions: StartingChampions
    champion_subset_count: ChampionSubsetCount
