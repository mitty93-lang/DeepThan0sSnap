# TileChargeLossForkRates v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Compare service setup and unit charges against effort for capacity expansion for selected crop speeds.

Use `charge_rates` with the charge_tradeoff inputs below plus rates and budget. Supply a [setup, per_unit] pair for each service in ceilings. All rates and the budget are nonnegative integers in one accounting unit. An addition of three units at [2,4] costs 14. Services with no expansion incur no charge. Setup applies once per expanded service after combining all reservations.

Each plan lists offers in increasing charge and decreasing effort. Every tied action set and its additions are retained. The zero-based funded_index chooses minimum effort within budget, breaking ties by smaller charge. Null means no offer fits. The physical allowance is a separate comparison returned in tradeoffs and affordable_index. These two budgets are evaluated independently.

### Exactness

Cost is nondecreasing in additions. Each action set therefore needs only its minimum sufficient additions at every service, including when rates are zero. The algorithm ranks every selection by charge then effort before applying the dominance test below. Repricing just the physical frontier would miss alternatives that reserve more units on cheaper services.

## TileChargeLossForkTradeoff compatibility

Use `charge_tradeoff` with the charge_headroom inputs below and allowance, a nonnegative integer budget for extra capacity across all services. Each plan lists tradeoffs in order of increasing additional_units and strictly decreasing effort. Each point retains every action set tied on both objectives. The zero-based affordable_index selects the lowest effort within allowance, breaking ties by fewer extra units. Null means nothing fits. An empty list means even unlimited expansion cannot satisfy the outage constraint.

### Exactness

Sort all selections by additional capacity then effort. Test outage survival as described below. Once a feasible selection is found, any later selection with higher effort or equal effort and more capacity is dominated. A strictly cheaper feasible selection cannot be dominated by any earlier point. Retaining ties and all strict improvements therefore returns the complete Pareto frontier. Its last affordable point minimizes effort at that budget.

## TileChargeLossForkHeadroom compatibility

Use `charge_headroom` with the charge_throughput inputs below plus ceilings. Map each service ID, including backups, to its nonnegative integer capacity. Units are comparable across services. A selected action reserves its entire units list before outages. Reservations cannot move between actions. Two actions reserving 3 and 4 units on a service capped at 5 require 2 more units there.

Each plan's headroom gives minimum additional_units, then minimum effort among those solutions. Each tied solution lists actions and additions as [service ID, extra units] pairs. Zero additional units means the plan fits now. Null headroom means no amount of extra reservation space suffices with the supplied actions and outage assumptions. See throughput_obstruction for the witness.

### Exactness

For any selection, each service must cover the sum of its reservations. Taking the positive part of each excess is necessary and sufficient independently per service. Enlarging a ceiling never changes an action's reserved units or restores an offline service. Thus the outage test below applies unchanged. Sorting all available selections by total excess and then effort, and retaining all passing selections at the first feasible pair, yields the complete optimum. This is static reservation planning.

## TileChargeLossForkThroughput compatibility

Use `charge_throughput` with the charge_fallback fields below plus units and demand. Both maps cover all groups. For each action give a list of positive integer capacities in primary then extra service order and a positive integer demand in the same units. The action works only if both the minimum live count and the demand are met. With capacities [3,1], required 1 and demand 2, losing the primary disables the action even though a backup remains. Capacities are reserved per action. No shared capacity allocation is inferred.

For each plan throughput_effort is minimum upfront cost and throughput_sets lists all tied solutions. Null cost means infeasible. In that case throughput_obstruction reports a breach and an allowed outage that leaves no available blocker. Compare fallback_effort to measure the effect of the capacity constraint.

### Exactness

Removing services cannot increase either the count or the sum of positive capacities. Every failing outage therefore extends to a failing outage of maximum allowed size. For each such outage mark every subset of disabled actions. A selection fails precisely when its selected blockers of some minimal breach are marked together, since every violation contains a minimal breach. Checking selections in price order through the first successful cost retains all minima.

## TileChargeLossForkFallback compatibility

Use `charge_fallback` with the charge_cascade fields below and a required map keyed by every group. Specify the minimum number of live services each action needs, an integer between one and its total number of dependencies. Its primary and extra dependencies count equally. For example with primary 0, extras [1,2] and required 2, any two of those three services suffice.

For each plan fallback_effort gives minimum upfront cost and fallback_sets lists all tied optima. Null effort indicates infeasibility. In that case fallback_obstruction reports a breach and an allowed outage defeating every available blocker for it. The cascade fields retain the comparison assuming every dependency is essential.

### Exactness

Each selected action becomes unavailable only when its live count falls below its requirement. Enlarging an outage can only remove more actions. Thus every failing outage extends to a failing outage of maximum allowed size. For each such outage mark every subset of disabled actions. A selection fails precisely when its selected blockers of some minimal breach are marked together. This follows because every violation contains a minimal breach. Enumerating selections by price through the first successful cost yields all minima. This assumes interchangeable services per action with no competition for service capacity.

## TileChargeLossForkCascade compatibility

Use `charge_cascade` with the charge_domains inputs below and an extra map. Every group needs an entry listing its additional dependency IDs, even if empty. Use distinct nonnegative integers excluding that group's primary domain. At most ten distinct IDs may appear across both maps. An outage removes each selected intervention relying on any failed dependency.

For each plan, cascade_effort gives minimum upfront cost and cascade_sets lists all tied choices. Null cost indicates infeasibility. In that case cascade_obstruction gives a minimal breach and a simultaneous outage that defeats even the full available selection. Compare domain_effort to see the primary-only result.

### Why this works

Adding outages only removes interventions. Every allowed outage extends to one of maximum allowed size, so checking those suffices. For each such outage we mark every subset of the lost actions. A selection fails exactly when its blockers for some minimal breach form a marked subset. Every violation contains a minimal breach by finiteness and the endpoint argument below. Enumerating selections in cost order through the first successful cost retains all optima. Dependencies are supplied explicitly. No probabilities or inferred service relationships are assumed.

## TileChargeLossForkDomains compatibility

Use `charge_domains` with the charge_redundancy fields below plus domains. Map every group key in costs to one nonnegative integer identifying a shared dependency. One outage removes every selected intervention assigned to that domain. Failures is the maximum number of simultaneous domain outages. Loss groups still activate individually under the original budget.

For each plan domain_effort is the minimum upfront cost and domain_sets gives every tied optimum. Null cost means infeasible. Domain_obstruction gives a minimal violation and the domain outages that remove even all available blockers for it. The resilient_effort and resilient_sets fields remain the comparison assuming individual action failures.

Proof. A minimal violation must intersect selected interventions in more distinct domains than the outage allowance. Otherwise losing exactly those domains permits that violation. Conversely the bound leaves a surviving blocker for each minimal violation after any allowed outages. Every violating set contains a minimal violation, so the condition suffices. Affordable intermediate losses are covered by the endpoint argument below. Checking every subset of the at most ten available actions in total cost order gives exact optima. The model assumes one domain per action and does not assign outage probabilities.

## TileChargeLossForkRedundancy compatibility

Use `charge_redundancy` with the charge_effort menu below plus failures, an integer from zero through ten. Select actions once and pay their full cost. Up to failures selected actions may then be lost. Lost actions no longer hold groups at baseline. All original group activation fees and the activation budget remain unchanged.

For each fixed plan, resilient_effort is the minimum upfront cost guaranteeing the target for every allowed failure pattern. Resilient_sets lists all tied selections. If impossible, the cost is null and obstruction gives one minimal breach and the available actions in it that could all fail together. The inherited minimum_effort and optimal_sets assume no action fails.

Proof. Every minimal breach must intersect the selection in at least failures + 1 groups. Otherwise all selected groups in that breach can fail together, making the violating scenario feasible. Conversely the stated intersection bound leaves at least one surviving blocker in every minimal breach after any allowed failures. By the endpoint argument below that suffices even for fractional increases. Test the full available set for impossibility, then enumerate all available subsets by total cost, retaining every feasible tie at the first feasible cost. There are at most 1024 subsets.

## TileChargeLossForkEffort compatibility

Use `charge_effort` with the same offline fields as charge_shield below plus costs, a map with exactly the same group keys as fees. Each value gives a positive integer effort to keep a group at its low loss, or null if that intervention is unavailable. These units are independent of the activation budget.

For each withdrawal plan read minimum_effort and optimal_sets. All least-effort ties are returned even when they have different sizes. A zero minimum means no intervention is needed. A null minimum means the target is impossible with available actions. In that case unavoidable identifies a minimal violation that cannot be blocked, including [] for baseline failure. The inherited stabilizers field remains the unrestricted minimum-count comparison and may contain unavailable actions.

The minimal violations below form a family of sets. An intervention succeeds exactly when it intersects each set. If even one set has no available member, no intervention succeeds. Otherwise selecting every available group works. Enumerating the at most 1024 subsets of available groups in increasing total effort and retaining the first feasible cost and all ties therefore gives the exact minimum.

## TileChargeLossForkShield compatibility

Use `charge_shield` with the same offline fields as charge_reach below. For each fixed plan this adds minimal_breaches and stabilizers. A stabilizer holds every listed group at its low loss for every option. All other groups retain their original ranges and activation fees. The budget stays unchanged. The returned stabilizers are all smallest sets by group count, assuming equal effort to hold each group low. [ [] ] means no action is needed. An empty list means stabilization is impossible because the plan already exceeds the regret target at baseline. Through and failure describe the original unstabilized plan.

Each minimal breach is an affordable set whose full rise violates the target and whose proper subsets do not. An additional rise can favor a plan, so supersets need not themselves violate the target. Nevertheless any violating set contains a minimal violation by finite descent and positive fees. A stabilizer must intersect every minimal violation, since any missed violation remains affordable. Conversely that intersection removes every violating scenario, including intermediate increases by the endpoint argument below. Enumerating subsets by cardinality and retaining all ties at the first feasible size gives the exact optimum. At most ten groups are accepted.

## TileChargeLossForkReach compatibility

Use `charge_reach` with the same offline menu as charge_breakpoints below plus a nonnegative integer target for permitted excess loss. Each entry in plans groups original zero-based option IDs by withdrawal set. Through is the greatest integer budget up to limit at which that fixed choice guarantees regret at most target. Null means failure at zero. Failure gives the first violating spend, raised groups, a cheapest rival withdrawal and the realized excess. Null failure means no violation within the tested horizon. Maximum is the longest guarantee of any fixed choice. Horizon means the result reaches limit. Limits or mandatory_conflict means no eligible choice.

Proof. For each pair the excess is affine in each shared group increase, so its maximum over any allowed set of groups occurs at an endpoint. Lower endpoints can be omitted without increasing spend. Thus testing all affordable subsets at full rise covers every possible violation. Sort by spend and then group tuple. Once a violating subset is affordable it stays affordable. A low-price optimum always survives budget zero if a menu exists. At most 1024 subsets are needed for ten groups independent of budget magnitude.

## TileChargeLossForkBreakpoints compatibility

Supply `charge_breakpoints` with one offline menu. Each option gives a nonnegative integer peak, a list of dropped items and a route array of common length. Covered lists exactly the non-null route positions in increasing order. Cap limits peak and drops limits dropped count. Bounds maps requested zero-based positions to positive integer low and high losses. Mandatory positions cannot be withdrawn. Groups maps each requested position to a nonnegative group number. Fees gives each group a positive integer activation fee. Limit is the maximum nonnegative integer activation budget. Use 1–64 options, up to 64 requested positions and up to ten groups.

Each inclusive budget interval reports the least worst-case excess loss relative to an informed choice and all tied withdrawal sets with zero-based option IDs. Limits or mandatory_conflict identify infeasible menus. The iterator input to tariff_repairs is now materialized before validation so repeated passes see the same options.

For each ordered pair of choices, their loss difference is affine in each group increase. Maximizing it requires only positive coefficients at full increase. After each group discard states dominated by cheaper states of equal or greater gain. They cannot improve any continuation. Sweep all surviving integer costs, maximizing over competitors and minimizing over choices. This retains every change in regret or winners without scanning the numeric budget. State growth may be exponential in group count.

## TileChargeLossForkTariff compatibility

Use `charge_loss_fork_tariff` with the ForkLinked input below. Read tariff at the same budget, deadline and quota band. The default uses individually reachable positions at minimum peak with full turnover. Each price ranges from 1 to 3. Group IDs are position divided by two rounded down. A group costs one unit per requested member to activate. At most two activation units are available. These are model units only.

For custom bands call tariff_repairs(band['options'], {0:[1,7],1:[2,6]}, [], 9, 4, {0:0,1:1}, {0:2,1:1}, 1) from main.py. Supply positive integer intervals, mandatory positions, peak cap, turnover limit, position to group mapping, group to positive integer fee mapping and a nonnegative integer budget. Any rise incurs the entire group fee. Members share a fractional rise. The output gives each optimal withdrawal, option indices and an adverse witness with a rival, raised groups and activation units spent.

For fixed candidate and rival, subtract low costs and aggregate signed price ranges by group. An activated group with positive net range can be raised fully. Others need no activation. For each group extend a snapshot of the reachable spends with that group once, keeping the largest gain at each exact spend. Induction over groups gives the optimal gain for each spend. Choose the cheapest maximum, then the worst rival, then minimize over candidate withdrawals. Memory scales with reachable spends per pair, potentially exponential in group count. Use small menus.

## ForkLinked

Use `charge_loss_fork_linked` with the ForkShock input below. Read linked at the same budget, deadline and quota band. The default assigns each individually reachable start a price from 1 to 3 at minimum peak. Positions 0 and 1 share a group, then 2 and 3, and so on. At most one group rises. Full turnover is allowed.

For custom pin bands call linked_repairs(band['options'], {0:[1,7],1:[2,6]}, [], 9, 4, {0:0,1:0}, 1) from main.py. Supply positive integer bounds, mandatory positions, peak and turnover caps, a nonnegative integer group ID per requested position and the maximum number of groups allowed to rise. Every member of a group moves by the same fraction of its own range. The result lists every best withdrawal, option indices, a rival and the group IDs raised to their upper bounds to witness maximum regret.

For each pair of withdrawals subtract the rival's low cost from the candidate's. Within each group subtract the rival's total price range from the candidate's. The difference is affine in independent group fractions between zero and one. Choose up to the limit of largest positive differences and raise those groups fully. Maximizing over rivals gives exact worst regret. The same rule includes fractional rises. Positive lower prices exclude redundant withdrawals. Group membership must be fixed and disjoint.

## ForkShock

Use `charge_loss_fork_shock` with the ForkStability input below. The shock table follows the same budget, deadline and quota bands. It prices each individually reachable position at 1, allows one position to rise to 3, uses the minimum peak and permits full turnover.

For a custom pin band call shock_repairs(band['options'], {0:[1,10],1:[1,6],2:[1,6]}, [], 9, 4, 1) from main.py. The last four arguments give mandatory positions, peak cap, turnover limit and maximum number of simultaneous price increases. Positions and option indices start at zero. Every minimizing withdrawal set includes matching options, a worst rival and the positions raised to their upper prices. All other prices stay at their lower bounds for this witness.

For chosen withdrawals A and rival B the baseline gap is the difference in their lower costs. Shared positions cancel. Only raising positions in A outside B helps the rival. Choose the largest allowed positive spreads on these positions. Taking the maximum over rivals and price vectors in either order gives the same regret. Minimize it over the fixed eligible menu before prices are known. A zero shock limit recovers lower-cost optimization. A limit covering every position recovers independent interval uncertainty. This model assumes no other dependence between prices.

## ForkStability

Use `charge_loss_fork_stability` with the ForkRepair input below. Look up stability at the same budget, deadline and quota band. Each individually reachable start at the minimum peak is requested with an independent price between 1 and 3. Full turnover is permitted. Choose a withdrawal set before prices are known. Regret is its extra cost over a choice made after observing prices.

For a custom pin band use stable_repairs(band['options'], {0:[1,3], 1:[2,5]}, [], 9, 4) from main.py. The last three arguments are mandatory positions, peak cap and turnover limit. Use positive integer price bounds. Each optimal choice lists withdrawn positions, option indices and one rival at its worst price vector. Indices start at zero. A regret of zero certifies optimality for every price in the box.

For fixed withdrawal set A and rival B, shared positions cancel. The cost difference increases with prices on A minus B and decreases on B minus A. Pricing A high and all other positions low therefore maximizes the difference against every rival simultaneously. Subtract the cheapest eligible cost at this corner and minimize over distinct sets A. Positive lower prices rule out extra voluntary withdrawals. The guarantee assumes independent bounds and a fixed eligible menu.

## ForkRepair

Use `charge_loss_fork_repair` with the ForkParticipation input below. Read repair at the same budget, deadline row and quota band as participation. The default requests every individually reachable start at minimum peak, uses unit withdrawal costs and permits full turnover. Each choice lists withdrawn positions and all matching option indices in that band. No changes are applied automatically.

For custom analysis import repairs from main.py and use repairs(band['options'], {0: 5, 1: 2}, [0], 9, 4). Prices are positive integers indexed by zero-based position. The last three arguments select mandatory positions, maximum peak and turnover limit. A limits result means no eligible option. A mandatory_conflict means none satisfies all mandatory positions.

Every eligible option forces withdrawal of its missing requested positions. Since all prices are positive, extra withdrawals cannot improve cost or tie. Discard options missing mandatory positions and minimize the sum of forced costs, retaining every tied witness. This solves the complete requirement set even when eliminating all smallest conflicts leaves larger conflicts.

## ForkParticipation

Use `charge_loss_fork_participation` with the ForkLeast input below. Look up participation at the same budget, row and band as least. For custom requirements import conflict_participation from main.py. Call `conflict_participation(band, [0, 2], 9, 4)` with a pin band, zero-based positions, spending cap and maximum turnover. Duplicate positions are ignored.

For a conflict, participation is a sorted list of [position, occurrences] pairs including zero counts. Divide each occurrence count by count to get the fraction of minimum conflicts containing that position. The every list contains the intersection. A position outside the first reported core can still matter in other minimum conflicts. Feasible and limits reports have no conflict statistics.

The recurrence below also retains per-position totals for shortest prefixes. Including a position adds the entire prefix count to that position. Equal-length merges sum these totals. The sum of all occurrences equals count times core length. Removing a position in every eliminates all current minimum conflicts, but larger conflicts may remain. Occurrences describe subsets, not causal effects or probabilities of failure. Sparse counters use up to one additional entry per required position per state.

## ForkLeast

Use `charge_loss_fork_least` with the ForkCore input below. Look up least at the same budget, row and band as core. Both diagnostics use the same default limits. For custom queries import least_conflict from main.py and call `least_conflict(band, [0, 2], 9, 4)` with a pin band, zero-based required positions, spending cap and maximum turnover. Duplicate positions count once.

The limits and feasible statuses follow ForkCore. For a conflict the core is the lexicographically first among the smallest infeasible subsets. Count is returned as `count`, the number of distinct subsets of this minimum size. Each witnesses entry gives an option index that works if the corresponding core member is omitted. Removing one position need not repair the full request.

Start with every affordable, turnover-compliant option. For each distinct position, either skip it or intersect the surviving options with those covering it. For each surviving set keep the shortest prefix, its multiplicity and the first tuple in lexical order. Longer prefixes cannot win because the remaining positions act identically on the same set. Equal-length prefixes represent distinct choices, so their counts add. The empty surviving set gives the exact answer. State count can grow exponentially in the smaller of the number of positions and live options. Use ForkCore when a deletion-minimal answer suffices.

## ForkCore

Use `charge_loss_fork_core` with the ForkPin input below. Each core row and band corresponds by position to the pin table. Its default diagnostic requests every individually reachable start at the lowest spending cap meeting the quota, without restricting turnover. The pins, cap and report appear together.

For other requests import explain_pins from main.py. For example, `explain_pins(band, [0], 9, 2)` uses a band from the pin table, a list of zero-based required positions, spending cap and maximum losses. Select the band using the budget, deadline and quota rules below. Supply nonnegative integer limits. Duplicate pins are harmless.

A feasible report names one minimum worst excess option by zero-based index. A limits report means no split meets the fixed limits even without pins. Otherwise core is an infeasible subset. Remove any single member and the corresponding witnesses entry names an option covering all remaining core members. Other original requirements outside the core may still conflict. No constraint is relaxed automatically.

Deleting dispensable pins in descending order leaves an inclusion-minimal conflict. Each retained pin was necessary when tested and its witness still works after further deletions. The result need not have minimum cardinality. The superset pruning proof below ensures the certificates also apply before pruning.

## ForkPin

Use `charge_loss_fork_pin` with the ForkTurn input below. In pin[budget] take the last row with by at most the deadline, then the first band with through at least the positive quota. Choose mandatory starts by zero-based position in retain[budget]. Positions can refer to any starts, even outside initial. Recheck positions when inputs change.

Keep options whose covered list contains every mandatory position, whose peak fits the spending cap and whose dropped count meets the turnover limit. Among those options select all with minimum worst. Missing rows, bands or options mean infeasible. For example, requiring position zero means checking 0 in covered. Empty routes count as covered. Without mandatory positions this gives the same optima as ForkTurn. The price benchmark and initial starts remain independent of pins.

A cheaper peak and fewer losses alone do not ensure that an option covers the required starts. Omit a split only when a strictly lower worst excess split costs no more at peak and covers a superset. That split also loses no more initial starts, so every query accepting the omitted split has a strictly better choice. Conversely, requiring the entire covered set at the exact peak witnesses optimality for each surviving split. This argument uses the positive endpoint prices and threshold reductions below.

## ForkTurn

Use `charge_loss_fork_turn` with the ForkKeep input below. For turn[budget] take the last row with by at most the deadline. Choose the first band with through at least the positive coverage quota. Missing rows or bands mean infeasible.

Each band identifies initial starts by zero-based positions in retain[budget] using the ForkKeep tie rule. Filter options by peak at most the spending cap and length of dropped at most your turnover allowance. Among survivors take all options with smallest worst. An empty selection means infeasible. The dropped list identifies lost original starts. New coverage cannot cancel those losses. The coverage quota still applies. Zero allowance reproduces ForkKeep. An allowance at least the initial count recovers ForkCeiling.

An option is omitted if another costs no more at peak, drops no more starts and has strictly lower worst excess. It can never win under either limit. Equal-score alternatives are preserved. All comparisons use fixed endpoints and the unrestricted ideals below. Turnover measures count only. Use the reported indices to inspect identities, not to infer feasibility under arbitrary identity constraints.

## ForkKeep

Use `charge_loss_fork_keep` with the ForkCeiling input below. Look up keep instead of ceiling using the same budget, deadline, quota and cap. Compare both tables to measure the cost of keeping the initial cohort. A non-null route, including an empty route, means the corresponding start is covered.

At the smallest feasible cap, take an option minimizing worst excess. Break ties by most starts reached, fewest total steps, then smallest insert and remove reservations in that order. Keep every start covered by this option at all higher caps. Each level returns all minimum worst excess splits meeting that promise. Endpoint ideals remain unrestricted by cap and cohort. Additional starts gained later can change. Recompute the cohort if the budget, quota, deadline or inputs change.

The baseline itself remains feasible, so protected worst excess never increases as the cap rises. It lies between the unrestricted optimum and the baseline score. Removing unused reservation down to route thresholds preserves coverage and strictly lowers both endpoint costs, so no optimum is lost by checking thresholds only. Run the same small inputs as ForkCeiling. The extra table repeats its finite search with a cohort filter.

## ForkCeiling

Use `charge_loss_fork_ceiling` with the ForkMargin input below. Reserve a split before prices are known. Choose the last ceiling[b] row with by at most the step deadline, then the first band with through at least the required positive number of starts. From its levels choose the last minimum no greater than the total cost cap. A missing row, band or level means infeasibility. The installation budget b is distinct from this cost cap.

A level lists every split attaining the smallest worst excess subject to that cap. Costs, ideal, excess, worst and routes follow ForkMargin. The ideal benchmark uses all splits meeting the coverage quota at the given endpoint, without a cap. A capped feasible split guarantees the endpoint ideal also fits the cap at that price. No single fixed split is assumed to attain both ideals.

Both cost and excess attain a maximum at an endpoint because the former is affine and the latter is convex. Hence a split becomes eligible at its larger endpoint cost. Sweep these thresholds in order and retain every change to the set of minimizers, including new ties. Increasing the cap cannot increase optimal worst excess.

## ForkMargin

Use `charge_loss_fork_margin` with the ForkQuota input below. Reserve a split before knowing the prices. At budget b take the last margin[b] row with by no greater than the step deadline and the first band with through at least the requested positive coverage quota. No matching row or band means infeasible. All optimal options are returned. Routes follow retain[b] as in ForkQuota.

Prices (insertion, removal) vary along the line segment from (1,3) to (3,1) in illustrative units. For each endpoint costs gives the split cost, ideal gives the cheapest feasible cost with known prices, and excess gives their difference in the same order. Worst is the larger excess. Minimize worst subject to the coverage quota. No probability model is assumed.

For a fixed split its excess over the best competitor is the maximum of affine differences, hence convex along the segment. Its maximum occurs at an endpoint. Enumerate every feasible threshold pair from the route groups before filtering by regret. A split that never wins at known prices can still minimize worst excess. Dominated splits cannot win because both prices are positive.

## ForkQuota

Use `charge_loss_fork_quota` with the ForkRatio input below. Choose the last quota[b] row with by at most the step limit, then the first band with through at least the requested positive number of starts. Missing rows or bands mean infeasibility. Each option minimizes insertion price times insert plus removal price times remove for the indicated inclusive ratio interval. Divide the insertion price by the removal price. Endpoints are exact pairs, zero is excluded and null high means infinity. Return every tie even when coverage differs. Reached counts covered starts and routes index retain[b] as in ForkBlind.

For each insertion peak, compute each start's smallest feasible removal peak. Coverage changes only at these values. A split away from either type of threshold can be reduced without losing coverage. Add one spare on each positive side. For each quota intersect the linear cost inequalities over all qualifying pairs. This keeps every cheapest split for positive prices, including isolated ties. Adjacent quotas with identical answers share a band.

## ForkRatio

Use `charge_loss_fork_ratio` with the ForkPrice input below. For budget b choose the last ratio[b] row with by at most the step deadline. An absent row means no reachable starts. Each row maximizes the number of starts with a fixed route robust to a single slot loss, then gives every cost-minimizing split for all positive ratios r of insertion to removal prices. The objective is r times insert plus remove. Endpoints low and high are inclusive numerator and denominator pairs. Zero is excluded and null high means no upper bound. At a tie return every optimum, including splits optimal at a single point. Routes index retain[b] as in ForkBlind.

For each possible insertion peak take the smallest removal peak for each reachable start and then the maximum over starts. Only insertion peaks present in the routes can improve the result. Add one reserve per positive peak, discard dominated splits and intersect the linear inequalities against every remaining split. Every omitted split costs strictly more for positive prices. Each returned route is shortest within its split, with lexicographic ties.

## ForkPrice

Use `charge_loss_fork_price` with the ForkBlind input below. At budget b, price[b] gives two fixed-route menus. insert3 charges three units per insertion slot and one per removal slot. remove3 reverses those prices. Both reserve capacity before the start is known and commit to a route after observing the start but before learning the lost side. A positive peak needs one spare slot on its side. Zero needs none. Use the last row with by at most the deadline and the first option reaching the requested quota. An absent option means infeasibility.

The solver enumerates every capacity split through budget plus one per side, sufficient even for a full replacement. For each split it uses shortest feasible routes. It orders by weighted cost, higher coverage, fewer total steps and then fewer insertion slots. It keeps only increases in coverage, so the first qualifying split minimizes cost. See ForkBlind for route indexing and the equal-cost baseline.

## ForkBlind

Use `charge_loss_fork_blind` with the ForkDerate input below. At budget b, blind[b] selects a common capacity split before learning the starting installation. Once the start is known, select one route that works after either single slot loss. This also permits the affected side to change between steps. Partner changes are unrestricted. Each destination must meet the peak ceiling.

Use the last row with by no greater than your deadline, then the first option meeting your coverage quota. If none exists the request is infeasible. Each option includes routes in retain[b] order. A null entry means that start is unserved. An empty list means already optimal. Other entries are destination indices into retain[b]. The optimization minimizes combined capacity, maximizes coverage, minimizes total steps, then minimizes insertion capacity.

For a fixed route, positive insertion and removal requirements each need one spare slot. A zero requirement remains zero. This follows by considering each loss separately. Both inequalities together are sufficient at every step. Raising each positive route requirement by one preserves dominance, so the existing nondominated routes suffice. Compare derate[b] to measure the effect of disclosing the loss in advance.

## ForkDerate

Use `charge_loss_fork_derate` with the ForkDeadline input below. At budget b, derate[b] compares capacity splits before losing one insertion or one removal slot. Loss persists throughout the route and is disclosed before choosing the path. A zero capacity stays zero. Every counted start must still reach an optimal installation under either loss. A different path may be selected for each loss.

Select the last row with by no greater than the deadline and the first option meeting the quota. No such option means infeasible. The steps field sums the slower of the two shortest paths for each counted start. Capacity cost, coverage and ties follow ForkDeadline. For a selected split use limits[b] to choose a shortest admissible route under each reduced capacity separately.

For each start, pair a route after insertion loss with one after removal loss. Each positive requirement in the affected dimension needs one extra slot. Taking the coordinatewise maximum of both requirements and the larger route length gives a sufficient reservation and deadline. Conversely every feasible reservation admits such a pair. Enumerating the pairs therefore preserves the exact minimum. Neither dimension needs more than b+1 reserved slots.

## ForkDeadline

Use `charge_loss_fork_deadline` with the ForkLimits input below. For budget b, deadline[b] compares common insertion and removal capacities across starting installations. These are alternative scenarios. Capacity is chosen before learning the start and is reusable each step. A partner may be changed freely at every destination.

For a deadline D take the last row with by <= D. For a target number of starts, take the first option reaching at least that number. Missing rows or options mean infeasible. Each option lists reached, per-step insert and remove limits, and steps summed across all reached starts using their shortest paths. Already optimal starts count at zero steps. Find routes in limits[b] by taking a shortest path within the selected capacities for each start.

The planner minimizes the sum of the two capacities, then maximizes coverage, then minimizes total steps and finally insertions. At each capacity cost only the best split can win. Scanning costs in order keeps exactly the strict increases in coverage. Between recorded path lengths no feasible set changes. A per-step limit above b cannot help since both endpoints contain at most b IDs.

## ForkLimits

Use `charge_loss_fork_limits` with the ForkBridge input below. At budget b, limits[b][i] lists the nondominated plans starting from retain[b][i]. Each plan gives per-step insertion and removal limits (insert and remove), and a path of zero-based destination indices into retain[b]. For fixed capacities, discard plans exceeding either limit and take a shortest remaining path. No remaining plan means unreachable. An empty path means already optimal.

Each step changes the installed IDs atomically. Every destination must meet the peak bound with its listed partner. The initial state may be infeasible. Partner changes between steps are unrestricted. The endpoint has the lowest possible total. These plans describe discrete changes only.

For each capacity pair, traverse backwards from all optimal destinations. Each wave adds predecessors one step farther away. Infeasible starts cannot be used as intermediate states. Ascending row order resolves shortest-path ties. Scanning capacity pairs in ascending order removes any result already matched in length or beaten by a plan needing no more of either resource. No step can insert or remove more than b IDs.

## ForkBridge

Use `charge_loss_fork_bridge` with the ForkEdit input below. At budget b, bridge[b][i] starts at retain[b][i]. Each path contains zero-based indices into that same retain table, excluding the starting point. Follow those rows in order, using each row’s added partner. An empty list means already optimal. Null means no path reaches the minimum total among feasible installations.

single permits one insertion or deletion per step. exchange additionally permits replacing one ID with another in one atomic step. Every destination must be eligible and meet the peak limit. The starting point may be infeasible. Partner changes are unrestricted between steps. No service guarantee applies within a step. The planner only reports options.

Breadth-first traversal visits states in increasing step count. Visiting neighbors by ascending row index breaks ties lexicographically by path. The first optimal destination therefore gives a shortest admissible transition. Atomic exchanges count as one step even though they change two IDs in ForkEdit.

## ForkEdit

Use `charge_loss_fork_edit` with the ForkRetain input below. edit[b] has one list per installed option in retain[b] order. Each list starts at the first feasible edit count and includes only strict decreases in total loss. For a change limit L take the last step whose edits do not exceed L. No such step means infeasible.

The target replaces the installed option before a withdrawal. One edit inserts or removes one ID. The optional added partner is separately budgeted, with no edit charge. Both options obey budget b. Use the same peak limit as ForkRetain. Ties prefer fewer edits, fewer removals and then lexical target order. A target equal to the installed set costs zero.

Every ID in exactly one set must change. Removing obsolete IDs before inserting the others attains that lower bound without exceeding b. Intermediate service is outside this model. Since retain already minimizes over partners for each target, comparing targets by edit distance and retaining only strict improvements gives the optimum for every limit.

## ForkRetain

Use `charge_loss_fork_retain` with the ForkCurve input below. At budget b, retain[b] lists every eligible unused fallback as installed. Read added as the one extra fallback to stock before learning which menu entry disappears. Choose either stocked option after that withdrawal, before demand is known. The original fallback stays in stock but need never be used.

Each route must meet pool[b].peak. A null total means no such plan exists. A numeric total with null added means keep the existing fallback alone. An empty list means no eligible fallback. Totals sum the gaps over all withdrawals and demands without weighting. Ties favor no addition, then fewer added IDs and lexical ID order.

For each fixed pair the withdrawals have independent choices. Summing their minimum feasible gaps therefore attains a lower bound for that pair. Trying every partner and the singleton gives the exact constrained minimum. The added work scales quadratically in eligible options and linearly in menu length.

## ForkCurve

Use `charge_loss_fork_curve` with the ForkPool input below. For each budget b, curve[b] contains the first feasible inventory and every strict decrease in combined loss as the number of available fallbacks increases. An empty list means no unused fallback fits. Use the last entry whose inventory fits the desired limit. The peak ceiling is pool[b].peak. Prepare the inventory first, then insert the assigned replacement for the withdrawn slot before demand and outages become known. Each option respects b individually.

For each slot choose the smallest summed loss within the ceiling, then smaller peak, size and IDs. For the inventory minimize total loss, option count, listed IDs and lexicographic order. Combined loss sums mutually exclusive single withdrawals. Each reservation defines a vector of costs across slots. Equal vectors need only their shortest lexicographically first representative. Enumerate sets up to the number of slots because an unused option can be removed. Stop when each slot attains its individual floor. This is exact for the stated model.

## ForkPool

Use `charge_loss_fork_pool` with the ForkSpare input below. For budget b, pool[b] gives the fewest distinct unused reservations needed before a single withdrawal to match the best worst-case shortfall possible with advance knowledge of the withdrawn slot. Each option individually fits b. Null means no unused reservation fits. The slots list follows span[b].menu order. After withdrawal insert that slot's replacement, then route by zero-based choices after demand is known and before outages.

The threshold is the largest of the per-slot minimum peaks. Every possible inventory has peak at least this large. Each backup covers the slots on which it meets the threshold. A cover attains the lower bound. While scanning sorted options keep the best inventory for each union of covered slots, ranked by cardinality, total listed IDs and lexicographic order. Equal unions admit the same future extensions. Within the winning inventory each slot favors lower peak, summed loss, size and IDs. This does not optimize total loss across inventories.

## ForkSpare

Use `charge_loss_fork_spare` with the ForkSwap input below. For budget b, spare[b] chooses one unused reservation before knowing which single menu slot will be withdrawn. The same option must fit any slot. Slots follow span[b].menu order. A null record means no unused reservation fits. Each option separately respects the budget. Only one option is activated, after demand is known and before outages. The backup can share sources with the original options.

Minimize the largest shortfall across all slot and interval pairs, then their summed shortfall, then replacement size and IDs. For each candidate and withdrawal, the best interval score is the maximum of the surviving and backup scores. Comparing these vectors for every unused candidate is exhaustive. Each slots entry records counts, first maximizing zero-based choices, worst shortfall and summed gap for that withdrawal. The top-level worst and gap summarize mutually exclusive withdrawals without assuming probabilities.

## ForkSwap

Use `charge_loss_fork_swap` with the ForkSpan input below. For each budget b, swap[b] follows span[b].menu order. Each record assumes just that exact reservation is withdrawn before demand is observed. The sources themselves remain usable. Keep the other options, replace the missing slot with a distinct option within budget, and route by zero-based choices in eligible interval order before outages. Null means no distinct replacement exists.

Loss is the number of uncovered cases relative to each interval optimum. Minimize maximum loss, then total loss, then replacement size and IDs. The remaining slots have a fixed best score on each interval. Taking its maximum with each candidate score yields the best attainable coverage for that candidate. Enumerating all unused reservations therefore gives an exact one-slot solution. Equal coverage routes to the first slot. A positive loss does not rule out rebuilding several slots.

## ForkSpan

Use `charge_loss_fork_span` with the ForkDuo input below. For budget b, span[b] lists the smallest menu of reservations attaining the separate optimal coverage on every eligible interval. Each option has its own cap b. Activate only one option after observing demand and before learning outages. choices uses zero-based menu positions in shared.eligible order. Ties favor fewer total listed IDs then lexicographic order. Route to the first tied winner. No eligible intervals gives an empty span list.

Each reservation covers the intervals where its score equals the column maximum. Keep the best partial menu for each union of covered intervals while scanning sorted reservations. Equal unions admit identical future additions, so discarding inferior prefixes preserves optimality. Full coverage exists by taking one maximizing reservation per interval. Every interval is individually optimal, so any nonnegative demand weights yield the same aggregate as separate planning.

## ForkDuo

Use `charge_loss_fork_duo` with the ten-field ForkShared input. The duo list is indexed by budget. Each option may use up to that budget. Decide on the menu before observing the demand interval. Activate just one option after learning the interval and before observing outages. Counts and zero-based choices follow shared.eligible order. Each eligible interval and outage subset pair has equal weight. If no interval is feasible, duo is empty.

For a fixed menu the best choice per interval is the option with greater coverage, breaking ties by first position. The sum of these maxima is exact because choices do not constrain other intervals. Enumerating all pairs and the best single reservation therefore maximizes coverage. Ties favor fewer options, then fewer total listed source IDs, then lexicographic order. Gain is relative to one shared reservation. Gap is relative to choosing freely per interval. If the single reservation already reaches that upper bound no pair is needed. Offline planning only.

## ForkShared

Use `charge_loss_fork_shared` with the ten-field ForkPortfolio input. The shared result lists eligible and excluded demand intervals and one plan per reservation budget. Before either demand interval or outage is known, choose a single set of opening sources to reserve. Preparation may adapt once both are known. Each eligible interval and outage subset pair counts once. Excluded intervals have no original feasible benchmark and are reported separately. If none qualify, budgets is empty.

Covered is the maximum number of covered pairs. Informed is the sum of separate interval optima at the same budget. Gap is their difference. Among maximizing sets, all smallest reservations are returned together with their coverage counts in eligible interval order. The algorithm evaluates the finite reservation family exactly. For each reservation sum its interval counts before maximizing. Each count is bounded by its interval optimum, so the gap is nonnegative and vanishes precisely when one feasible reservation attains every interval optimum. Offline calculations only.

## ForkPortfolio

Use `charge_loss_fork_portfolio` with the ten-field ForkCoverage input. For each interval, portfolios gives a profile for every reservation. Counts at index k give covered outages with exactly k affected sources. Each entry of budgets maximizes the sum of those counts under that reservation cap, then minimizes the number reserved. All tied choices are listed. The informed score allows changing the reservation after learning k. The gap is informed minus fixed coverage. Empty profiles and budgets mean there is no feasible original benchmark.

Every outage subset has equal weight in the default result, including the empty set. These are scenario counts. To model other mixes multiply each count at k by a nonnegative weight per subset of size k before summing. If using probability masses by size, divide each mass by the number of subsets at that size first. Enumerating reservations makes this exact for any such mix. Summing column maxima bounds the maximum row sum, with equality exactly when one feasible reservation attains every column maximum. This is an offline planning tool.

## ForkCoverage

Use `charge_loss_fork_coverage` with the ten-field ForkSafeguard input. For each interval, coverage gives rows indexed by the exact number k of affected opening sources. Each row reports the total number of k-source outage sets and a budgets array indexed by the maximum number of sources reserved in advance. Each budget reports the largest number covered without repairs and every smallest reservation attaining that count, ordered by source IDs. Empty rows mean there is no feasible original benchmark.

An affected reserved source remains eligible for opening, subject to the usual temporary blockage. Preparation adapts to observed permanent losses. An outage D is covered by reservation R precisely when D minus R needs no restoration. We count each original D once even if it has the same residual losses as another. All subsets of a given size have equal weight. Counts describe synthetic scenarios, not measured outage probabilities. This tool makes no real reservations.

## ForkSafeguard

Use `charge_loss_fork_safeguard` with the ten-field ForkRestore input. For each interval, safeguards gives plans indexed by the maximum number of permanently unavailable opening sources. Each plan lists all minimum sets to reserve in advance, assuming equal cost per source. Reserved sources remain eligible despite permanent unavailability. Temporary round blockage still applies. Select the actual preparation after learning permanent availability and before observing the change limit. An empty plans array means no original benchmark. A single empty reservation means no protection is needed.

A permanent exclusion that leaves no qualifying preparation is a blocking set. To prevent every blockage of size at most k, reserve a set meeting each inclusion-minimal blocking set of size at most k. Necessity follows by considering that exact exclusion. Sufficiency follows because every blocking set contains a minimal one. We enumerate by increasing reservation count and retain all ties in source order. The returned blockers certify the requirement. This is offline planning only.

## ForkRestore

Use `charge_loss_fork_restore` with the ten-field ForkOptions input. For each interval, restorations gives a repairs array indexed by unavailable-source mask. Source j uses bit j−1. Each entry lists all smallest sets of sources to reinstate, in lexicographic order, assuming equal effort per source. [[]] means ready now. An empty repairs array means there is no feasible original benchmark. Temporary first-step blockage remains in the model after reinstatement. This is an offline planning calculation.

For unavailable set D, any qualifying preparation contains a minimal one S. Using S requires restoring every member of its intersection with D, and restoring exactly that intersection suffices. Hence the distinct shortest intersections are precisely all minimum repairs. For example, if the only minimal preparation is [1,2], mask 5 excludes 1 and 3, so the only minimum repair is [1].

## ForkOptions

Use `charge_loss_fork_options` with the ten-field ForkCover input. Each entry of preparations lists every inclusion-minimal source set meeting all informed benchmarks, ordered by size then IDs. Essential sources belong to every such set. For each source in ID order, without gives the smallest qualifying preparation excluding it, breaking ties by IDs. A null entry means exclusion is impossible. With no feasible benchmark, sets and essential are empty and all exclusions are null. A preparation exclusion removes a source from first-step eligibility in every round, in addition to any temporary blockage. Later steps may still use it.

A superset preserves feasibility and cannot increase worst loss. Every successful preparation therefore contains an inclusion-minimal one. Scan qualifying sets by increasing size, discarding supersets of retained sets. This preserves every feasible exclusion and establishes necessity by intersection. To test several exclusions, take the first listed set disjoint from them.

## ForkCover

Use `charge_loss_fork_cover` with the same ten-field entries as ForkHedge. For each interval, covers gives the fewest opening sources to prepare before the change limit is known. Ties use ascending lexicographic source IDs. A schedule needs two feasible sources per count. Each limit has a worst cumulative loss, a witnessing sequence, the optimum with advance knowledge and at most three sources, and the margin (optimum minus worst). A null shortlist means there is no feasible benchmark. Earlier fields retain their original limits.

For a fixed sequence of exclusions, adding sources can only lower or preserve the cheapest available cost. Map exclusions outside the smaller set to zero, which cannot add changes. Thus the union of informed choices meets every benchmark. Exhausting sets through the full input size finds a minimum. A feasible cover needs more than three sources exactly when the minimum maximum regret under the three-source cap is positive.

## ForkHedge

Use `charge_loss_fork_hedge` with the same ten-field entries as ForkHedge. The interval of required counts is known before preparation. The number of changes to the unavailable first source is unknown. Each hedge gives one shortlist for all limits. In each round use the primary unless it is unavailable to start, then use the alternate. The excluded source must be available later in that round. Fetch its chosen opening plan from first_costs.

For each limit the profile gives worst cumulative loss, the optimum if that limit had been known in advance, the difference called regret, and a worst exclusion sequence. A null shortlist means the interval is infeasible. Max regret is the greatest excess over the informed optima. Total regret sums excesses across alternative limits without assigning probabilities.

Proof. For each limit the existing recurrence obtains the exact worst loss of every feasible shortlist. Subtract the minimum loss at that limit from each entry in the same column. Minimize each shortlist's maximum difference, then its sum of differences, largest individual round loss, size and sorted identifiers. This examines every permitted shortlist. Zero maximum regret holds exactly when some common shortlist attains every informed optimum.

## ForkSwitch

Use `charge_loss_fork_switch` with the same ten-field entries as ForkSwitch. For each interval, switches reports one plan per limit on changes to the unavailable first source. Run one round per count in ascending order. The temporary restriction applies only to the first step of each round. Prepare the shortlist before starting. For each count use the primary unless it cannot start, in which case take the alternate. Find the corresponding plan under first_costs.

Worst is the maximum sum of lost shared steps over allowed changes. Witness gives a sequence of excluded identifiers attaining that bound, with zero representing no exclusion or an exclusion outside the shortlist. A null shortlist means the interval cannot tolerate one unavailable first source. Each limit is optimized independently. Ties prefer lower peak loss, smaller preparations and sorted identifiers.

Proof. Keep the greatest accumulated loss for each final exclusion and exact number of changes. Extend by every next exclusion, charging one change if the identifier differs. Paths sharing that state have identical possible continuations, so only the greatest sum is needed. Keep the lexicographically earliest witness on ties. Maximize over states within the limit and minimize over all feasible pairs and triples. Zero changes recovers ForkSwitch. Allowing every transition yields the sum of the per-round worst losses for each preparation.

## ForkSeries

Use `charge_loss_fork_series` alone with the same ten-field entries as ForkSeries. Each series interval represents one separate round per count from low to high. Prepare two or three first sources. The same one may be unable to start in every round but remains available later in each order. Use blocked 0 when all can start. Other rows name the excluded source and give the best first source for each successive count. An unlisted exclusion outside the shortlist uses row 0. Read the full plan under first_costs. A null shortlist means the guarantee is infeasible.

The objective minimizes the worst sum of lost shared steps under a single fixed exclusion, then peak loss in any round, shortlist size and identifiers. Changing reports the sum if the exclusion could vary between rounds for this shortlist. This distinction matters when different counts have different preferred starts.

Proof. For each count choose the least loss among available prepared openings, breaking ties by identifier. These choices minimize every round simultaneously. Removing the primary increases its loss by the gap to the alternate. Thus for a fixed exclusion the total equals the sum of primary losses plus the sum of gaps belonging to that excluded primary. The largest such group sum cannot exceed the sum of all gaps. Enumerating every pair and triple gives the optimum.

## ForkStandby

Use `charge_loss_fork_standby` alone with the same ten-field entries as ForkStandby. For each interval, standby lists the sources to prepare before the required choice count is known. When the count arrives, use its primary unless that source cannot start. In that case use its alternate. Read the corresponding plan under first_costs. A source unable to start must be available for later steps. This report does not cover permanent outages.

A null shortlist means no preparation of up to three sources can guarantee a feasible start for this interval under one temporary exclusion. The worst and total fields summarize the per-count losses under the least favorable exclusion for that count. Each loss is a number of guaranteed shared steps relative to the unrestricted optimum.

Proof. Removing one opening can force the second-lowest feasible loss by excluding the best opening. At least one of the two best openings survives, so this bound is exact, including ties. Enumerate all pairs and triples. Minimize worst loss, then sum of per-count worst losses, then size and sorted identifiers. Counts are known before selection, so the schedule witnesses the guarantee.

## ForkBackup

Use `charge_loss_fork_backup` with the same ten-field entries as ForkBackup. You may prepare up to two first sources before the count becomes known and then take one of them. This assumes either source is available. It does not simulate a failed source.

For each inclusive interval, backups gives the best shortlist, minimizing worst lost steps, total lost steps, then shortlist size and lexicographic order. For each count, use the source indicated in schedule and look up its plan under first_costs. A null shortlist means at least one count has no feasible opening after a mandatory first step. A null outer result means even the unrestricted two-way fork is impossible.

Proof. For a fixed shortlist and a given count the least feasible regret dominates every other choice in both objectives. The count is known at selection time, so these individual minima can be achieved simultaneously in the decision rule. Enumerating every singleton and unordered pair therefore gives the global optimum for this preparation budget. Including singletons ensures the best worst loss cannot increase over ForkBackup.

## ForkCost

Use `charge_loss_fork_cost` alone with the same ten-field entries as ForkRange. Use this report when you must take one step before the required number of alternatives becomes known. A null result means no two-way fork exists even without that commitment.

For each source, first_costs gives a witness plan for every feasible choice count after that step. A null plan means that this count becomes impossible. Regret measures lost guaranteed shared steps against the unrestricted optimum for that count. It does not measure financial cost. For each inclusive interval, recommendations lists all first sources tied for smallest worst regret and then smallest total regret. An empty list means wait, since every first step breaks at least one requirement. The plans can adapt after the count is known.

Every fork after choosing source j has a prefix beginning with j. Restricting the original search to these prefixes therefore exhausts exactly the remaining possibilities. Removing options cannot improve the optimum, so the reported differences are nonnegative. Minimizing the largest difference over all sources feasible throughout an interval gives the least possible worst loss for a mandatory first step.

## ForkRange

Use `charge_loss_fork_range` alone with the ten-field ForkStart entries below. Each non-null result adds ranges. Select the inclusive low and high counts that bound your requirement. For example, low 2 and high 3 covers either two or three choices. A missing range is infeasible. If even two choices are impossible the result is null.

Before starting use fresh. If you already followed the full uncertainty start at the top level, use continued. The latter preserves all previously committed positions. Each entry contains start and aligned rows for this interval. Follow start once. When the exact count becomes known use its aligned row as below. Positions are absolute, including steps already taken. Do not switch between narrowed ranges after committing their extra steps. If only one count is possible use its singleton interval.

For each count, collect the initial segments of all openings attaining the optimal guaranteed length. Intersect these sets for the requested interval. Every segment in the intersection can be completed optimally for each possible count. Conversely a valid commitment must be in every set. For continued, further restrict candidates to extensions of the original start. That start is always a candidate because the interval only removes requirements. Use the longest remaining segment and resolve ties by numeric order. Restricting the interval cannot shorten the optimum under the same prior commitment. At most five feasible counts give at most fifteen intervals. Constraints concern completed plans.

## ForkStart

Use `charge_loss_fork_start` alone with the ten-field ForkWidth entries below. The start list gives the longest opening you can commit before learning how many choices you must retain, across all feasible counts from two upward. If empty, learn the count first. A null means even two choices are unavailable. A required count above the largest returned count is infeasible.

Follow start once. When the count becomes known, use its aligned row and finish the remaining part of that row's prefix. Choose a listed next source. Use the corresponding common sequence and model plans as below. All sequences are absolute from position one. The widths array preserves the independent recommendations for comparison. Use aligned after committing the start. The primary guaranteed length for each count is unchanged, though secondary preferences may change. Constraints apply to completed orders.

For each count keep all openings attaining its best guaranteed length. Include every initial segment of those openings, including the empty sequence. Intersect these sets across counts. Membership is necessary because every optimal continuation starts with its committed steps. It is sufficient because each count can then select an optimal opening extending those steps. Maximize length within the intersection and break ties by earliest numeric sequence. Reapply the ForkWidth ranking among compatible openings for each count. This never requires enumerating combinations of plans. With at most six sources the intersection uses at most five sets.

## ForkWidth

Use `charge_loss_fork_width` alone with the ten-field ForkGuarantee entries below. The original two-choice result remains at the top level. The widths list gives a separate plan for each feasible minimum number of distinct next sources, starting at two. Required is a lower bound. Some plans retain additional actions at no cost. A missing width is infeasible. A null result means even two actions are unavailable.

Select one width before committing any positions. Openings can change as the required width increases. Follow its prefix, choose a listed source, then use that source's common sequence and model-specific plans as described below. Guaranteed counts shared positions from the start, including the opening and the selected source. These bounds apply to the listed complete orders only.

Proof. At an opening, sort each distinct source's maximum shared length from largest to smallest. The entry at rank w is achievable by retaining all sources reaching it. A higher threshold would leave fewer than w. Maximize this value over all openings, then prefer a longer opening, more qualifying choices and the earliest opening. Since the feasible family shrinks with w, the optimum cannot increase. One prefix index serves every width. With at most six sources there are at most five returned plans.

## ForkGuarantee

Use `charge_loss_fork_guarantee` alone with the ten-field ForkHorizon entries below. Follow prefix, choose any source in horizons, then follow its common sequence from the beginning including that prefix. Learn the model before the first position beyond common and finish using the corresponding order in plans. If common is a complete order no decision is needed. Guaranteed is the minimum common length over all displayed actions, including the opening and selected source. It measures positions in this finite model only. A null means no opening supports two shared actions.

For each opening, the second largest achievable common length among distinct next sources is the best minimum attainable while retaining two choices. Indeed any higher threshold admits at most one source, and the top two attain this one. Maximize this threshold globally, then prefer a longer opening, more qualifying sources and finally the earliest numeric opening. Offer every source attaining the threshold or better, excluding weaker sources. Branch rows give counts and earliest examples for each offered source. Use plans for the optimized continuation.

Every sequence possible before learning the model is a prefix of an order under each model. Index all such prefixes, propagating each to every earlier decision along it. The deepest descendant under each next source therefore gives its exact attainable length. Ties use the earliest common sequence then earliest orders. There are at most 2 n n! prefix insertions and n squared times n! ancestor visits for n at most six. Constraints apply to completed orders.

## ForkHorizon

Use `charge_loss_fork_horizon` alone with the ten-field SharedFork entries below. The baseline and original shared fork are preserved. A null still means no qualifying fork. The new horizons list contains one record per shared next action. Choose a source and follow its entire common sequence from the start. If common covers every position, this order works for both models. Otherwise learn the model before the next position and finish with the corresponding order in plans. The two plans follow model order. Additional counts how many common positions follow the chosen source. Branch examples from SharedFork are separate witnesses and need not realize this delay.

Example. If the only completions for source 1 are 1234 and 1243 in the respective models, common is [1,2]. Commit 1 then 2, and learn the model before position three. There is one additional common position after 1.

Proof. Index all feasible orders under every nonempty prefix, recording the first lexicographic witness in each model. A prefix permits postponement exactly when both witnesses exist. For each allowed source, select the deepest such prefix extending the opening and source. A longer postponement would imply a deeper indexed prefix. Ties prefer the lexicographically earliest common sequence then the earliest witness per model. At most 2 n n! prefix insertions are needed with n at most six. This is a conditional optimum for the selected SharedFork opening and source. Constraints apply to complete plans.

## SharedFork

Use `charge_loss_shared_fork` alone with the ten-field PrefixFork entries below. Each result contains the baseline and a shared fork or null. Follow prefix in order. You may then choose any next source listed in branches before learning the model. The two lists use identical source keys in ascending order. After learning the model use its row for that key. Each row gives the source, number of completions and first feasible full order in that model. The remaining steps may differ. Constraints apply to complete orders. No claim of independent protection against failures is implied.

A null means no common opening leaves at least two distinct next sources feasible in both models. This includes infeasible inputs to the planning problem. For example, next sets 1 and 2 versus 2 and 3 leave only source 2 in common, even though each model has two actions.

Maximize opening length, then number of shared actions, then the minimum completion count over all shared actions and both models. Resolve ties by earliest numeric opening. Forced earlier steps do not exclude a later fork.

Proof. Each feasible order contributes exactly once at each proper prefix to the bucket for its next action. Intersecting action keys at the same prefix therefore retains exactly the choices with a witness in both models. Testing all groups and ranking the eligible ones yields the stated optimum. At most 2 n n! bucket contributions are needed for n at most six.

## PrefixFork

Use `charge_loss_prefix_fork` alone with the ten-field PrefixPath entries below. Each result contains the baseline and a fork or null. Follow prefix in order. After learning the model, inspect its list in branches. Each item gives a distinct next source, the number of feasible completions starting that way, and the earliest such full order. A null means no shared opening leaves two different immediate choices in each model. This includes cases where an entire model is infeasible. The next choices can differ between models. Constraints apply to complete orders. Different choices do not establish independent failure protection.

The planner maximizes opening length, then the smaller number of next choices, then the smaller number of full completions across models, then prefers the earliest opening. An earlier step can be forced. In particular a single possible first source can lead to a later fork.

Proof. Every feasible full order contributes exactly once to each of its proper prefixes under its next source. Therefore the number of keys in each model bucket counts distinct next actions exactly. Filtering both buckets for at least two keys and ranking every remaining prefix solves the stated finite optimization. At most 2 n n! contributions are needed for n at most six.

## PrefixPath

Use `charge_loss_prefix_path` alone with the ten-field PrefixReserve entries below. Each query returns the baseline and one sequence of nested openings or null when either model has no feasible order. Follow the last prefix one position at a time. If the model becomes known earlier, choose a completion for that model from the row for the number of positions already committed. Each row gives exact counts and up to two example orders for each model. The constraints concern completed orders only.

The first priority is the longest feasible common opening. Among those, maximize the sum of the smaller completion counts over all nonempty steps. Break ties by the sum of count products over those steps, then the lexicographically earliest opening. Every step receives equal weight. A step can have fewer backups than the independently optimized PrefixReserve row.

Proof. Every feasible common opening has a completion in both models. Removing its last position preserves those completions, so each deepest opening determines a valid chain of ancestors. Grouping every permitted order by all its prefixes counts both sets exactly. Evaluating the stated objective on every deepest group therefore covers all eligible paths. For n sources, at most 2(n+1)n! order references are stored across groups, with n at most six.

## PrefixReserve

Use `charge_loss_prefix_reserve` alone with the ten-field PrefixChoice entries below. Each query returns its baseline and a profile, or null when either model has no feasible order.

Choose the length of the opening you must commit to. Its row gives the common opening, counts of feasible complete orders in model order, and the smaller count as guaranteed. Alternatives lists up to two complete orders per model. If you need a backup under either model, use the last row with guaranteed at least two. When none qualifies, there is no such opening, even before committing. Each length is optimized independently. Never concatenate rows. Distinct orders need not survive the same failure.

For each length group every feasible order by its opening. Discard groups missing either model. An opening permits at least r choices after learning the model exactly when both counts are at least r. Maximize their minimum, then their product, then prefer the lexicographically first opening. A longer opening can only lose completions, so the optimum cannot increase and no later row can follow an empty level. For example counts [2, 2] beat [1, 5] even though the latter admits more pairs.

## PrefixChoice

Use `charge_loss_prefix_choice` alone with one to sixteen entries. Extend each eight-field FixedOrder entry with a hard move cap from zero to the source count and a nonnegative allowance fraction. For example append 2 and [1, 5] to permit two moved sources and a decline of 0.2. The original target in field eight remains binding.

Each query returns the baseline and either null if a model has no legal plan or the longest shared prefix and both complete orders in model order. Use the prefix before learning the model and then follow its remaining order. This is an order constraint. It makes no claim about intermediate scores or costs before completion. Index k of pairs_at_least counts ordered pairs sharing at least k leading positions. Index zero counts every feasible pair. The final count is the number of common complete orders. Ties use the lexicographically first pair.

Proof. Keep all legal orders meeting the three constraints separately for each model. For every length, group the second list by its initial positions. Each first order can pair with exactly the members of its matching group. Summing these sizes counts each pair once. The largest length with positive count is attainable and no longer prefix is possible. The search avoids forming the Cartesian product. At most 720 orders per side are inspected per length.

## FixedOrder

Use `charge_loss_fixed_order` with the same one to sixteen entries as SharedBudget. Field eight is the nonnegative target fraction. Use this mode alone. Commit to one order before learning which model applies.

Each query returns the baseline and rows indexed by the original move cap. Empty rows mean no joint plan is available. Each option gives one source order, the extra moves required, the reduction needed in the score target and the outage allowance required. Scores and allowances show both model values in the original model order. All fractions are exact. To retain the original target filter for score_cut equal to [0, 1].

Proof. Enumerate every permitted permutation, at most 720. A common order achieves the smaller score and requires the larger allowance. Compute both before pruning. An order dominated in just one model can still be necessary. Sort by extra moves, score cut and allowance, then prefer the highest minimum score and lexicographically first order. A triple is redundant exactly when an earlier retained cut and allowance are both no larger. For example, a common order scoring 1/2 and 3/4 needs a cut of 1/4 at target 3/4.

## SharedBudget

Use `charge_loss_shared_budget` with the CapRepair entries below. Decide the limits first. Choose an order after learning which model applies. This assumes the model becomes observable before acting.

Each model adds shared_budget with matching rows and options. For a given cap and option, allow extra_moves more moves, lower the requested score by score_cut and permit the stated outage allowance. The zero-based option_index selects the witness in that model's repairs row for the same cap. Empty rows across the entire result indicate an unavailable model. For identical limits, the first pair of witnesses in input order wins.

Proof. Any feasible common budget covers one efficient repair per model, since replacing a dominated repair never increases a requirement. The coordinatewise maximum of the two repairs suffices. Sorting these maxima by moves, cut and allowance means an earlier row can dominate a later one precisely when its cut and allowance are no larger. Tracking the least allowance at each retained cut implements this test exactly. This gives all minimal budgets, without requiring identical plans across models.

## CapRepair

Supply one to sixteen SoftCap entries in `charge_loss_cap_repair`. The final fraction is the desired score. Use a single mode per request. Each model retains the SoftCap results and adds repairs, one row for each initial move cap. The starting outage allowance is zero. When the first report exceeds the fee budget there are no rows. Report costs and movement rules stay fixed.

Each option gives extra_moves above the cap, score_cut below the requested score, revised_target, the required per-outage allowance and an exact plan. The plan limit records the move count used, which can be less than the initial cap. Lower values are preferable on all three changes. To enforce a firm rule, retain only options with zero change for it. If no options remain the firm rules cannot be met together. Nothing is changed automatically.

Proof. At the exact move count of any order, consider the forward winner at that order's minimum allowance. The winner has no lower score, uses no more moves and needs no greater allowance. If it uses fewer moves, it also wins at its own move count. Thus only forward winning steps at their own move counts are needed. Sort by allowance, extra moves and score cut, breaking equal triples by higher score then fewer moves. For each extra-move budget track the least cut encountered within that budget. Discard a triple if the tracked cut is already as small. Earlier allowances cannot be larger, and no later triple can dominate an accepted one. One plan represents each distinct efficient triple. These are modeled tradeoffs only.

## Soft cap mode

Use `charge_loss_soft_cap` with one to sixteen MoveTradeoff entries. Keep the eighth pair as the desired minimum score. Use only one mode per request. Each model retains targets and tradeoffs, and adds soft_caps in cap order.

For cap c and nonnegative penalty p, minimize allowance + p times max(0, moves minus c) among the efficient tradeoffs. On equality prefer fewer moved sources. The penalty is a preference in allowance units, separate from actual expenses. The choice field gives the moves identifier in tradeoffs for the best point within c, with the fewest moves at equal allowance. Its plan can differ from the score-maximizing plan in targets. The penalty fraction is the least price making this choice win. Ties lists the other efficient move counts tied at that price. For a unique efficient winner choose a strictly larger price if ties is nonempty. If no point reaches the goal within the cap, choice and penalty are null. Empty soft_caps means the initial report is over budget.

Proof. Let a be the minimum allowance under c. Every efficient pair (k,b) outside the cap requires p ≥ (a − b)/(k − c) to avoid beating a. Take the maximum of zero and these ratios. At equality the smaller move count wins and below any positive threshold at least one over-cap point beats a. No under-cap option improves on a. This also recovers each efficient point by using its own move count as the cap, including points missed by a constant price on all moves.

For example, with allowances 1/4, 3/16 and zero at two, three and four moves, cap three needs a penalty of 3/16. The four-move point ties at equality. The computation uses modeled outcomes only.

## Linear price comparison

Supply one to sixteen ScoreTarget entries in `charge_loss_move_tradeoff`. The last pair in each entry specifies the target score. Use one mode at a time. Each model retains its targets and adds tradeoffs, a list ordered by increasing moves. Each point gives the number of moved sources, least allowance and a winning plan. Empty tradeoffs mean the goal is unreachable. If targets is also empty the first report exceeds the cap.

Use price_interval to minimize allowance + price times moves for any nonnegative price. This price is a preference in allowance units per moved source, separate from the physical costs already in the score. Both endpoints are inclusive and ties are retained. A null upper endpoint means no upper bound. A null interval means no linear price selects the point, though a hard move cap can still make it useful. All fractions are exact.

For example, if the only efficient choices were two moves at 1/10 and four moves at zero, both would minimize this expression at 1/20 per move. Below that price four moves win. Above it two moves win.

Proof. Each higher move cap includes every earlier plan. Keep only the first feasible cap and strict decreases in the least allowance. Each saved plan uses exactly that cap, since otherwise the preceding cap could already attain its allowance. Every omitted feasible pair is dominated. For a retained point (m,a), require a + p m ≤ b + p k for every other pair (k,b). Higher k imposes a lower bound on p and lower k imposes an upper bound. Their intersection with nonnegative prices is the full interval. Computing it takes quadratic time in the number of retained points. These are modeled tradeoffs only.

## Score target mode

Supply one to sixteen entries in `charge_loss_score_target`. Use the AllowanceMap layout below with one change. The eighth field is the desired minimum blended net score as a nonnegative [numerator, denominator] pair. For example [1, 5] requests at least 0.20. Use only one mode at a time.

Each model returns targets in place of migrations. For each move limit, allowance is the smallest permitted decline relative to the original order under any listed outage that makes the target attainable. The plan is the best at that exact allowance and previous is the best score immediately below it. At zero allowance previous is null. Ceiling is the maximum possible score under the move limit and shortfall is max(0, target minus ceiling). An unreachable target has null allowance and plan, with previous equal to ceiling. An empty targets list means the first report exceeds the cap. The score is a weighted objective, so it need not hold separately in every outage.

Proof. Increasing the allowance only adds feasible orders. The best score cannot decrease. Scan the exact starts in ascending order and return the first score at least the target, including equality. Every smaller allowance selects a lower score. The final interval covers every remaining allowance, so its score proves the ceiling. After computing the map this search is linear in its number of intervals. This is a modeled planning result only.

## Forward allowance map

Use `charge_loss_allowance_map` with one to sixteen EventGuard entries. Keep the eighth field, the current allowance as a nonnegative fraction. The standard migrations fields give the current choice for each move limit. Each row now includes steps, the entire decision map for that limit. Start at zero and use the last step whose start is at most your allowance. Each start is an exact [numerator, denominator] pair. Each plan contains the complete EventGuard row. The last interval continues indefinitely. Ties may change the chosen plan without raising the score.

For example, if starts are [0, 1] and [1, 50], the second plan first applies at exactly 0.02. The actual thresholds depend on the supplied inputs. Each map holds the risk weight, event list, prices and other inputs fixed. It describes modeled outcomes only.

Proof. For an order with smallest event change d, feasibility begins at max(0, −d). Its objective and tie priority are independent of allowance. Sort orders by threshold, then by the existing preference rule. Scan the sorted list within the move limit, keeping only strict improvements in preference. The first feasible order at a shared threshold already outranks every later order there. The original order is feasible at zero. Between consecutive starts no unseen candidate can change the winner. At most n! plans occur per limit for n sources.

## Single allowance mode

Use `charge_loss_event_guard` for one to sixteen entries. Append an eighth field to each RiskMix entry, a pair [numerator, denominator] of nonnegative integers with a positive denominator. This is the maximum permitted decline in loss units for any listed outage. Use [0, 1] to require every event to do at least as well as staying in place, or [1, 50] to tolerate a decline of 0.02. Equality is allowed. The cap applies after movement costs, even when the report policy skips buying.

For each move limit, migrations gives the highest scoring feasible order. The signed fraction min_change is the smallest difference between its optimized net saving and that of the original order under the same outage. change_event is the smallest mask attaining that difference. The outage field instead describes the smallest absolute net outcome. A negative change can occur even when all net outcomes are positive. These constraints protect only the listed scenarios and assume availability is known before report selection.

Proof. Cache the optimum by unavailable source subset. For each position failure pattern, the original assignment loses the sources with those same indices. Compare its cached value to the candidate value less the movement charge for this pattern. Testing the smallest difference against the negative allowance is equivalent to testing every inequality. Identical failure patterns have identical differences, so grouping retains both the bounds and the total weight. The unchanged order is always feasible. Maximizing over surviving permutations for each move budget is exact. Increasing the allowance can only enlarge the feasible set.

## Weighted risk mode

Use `charge_loss_risk_mix` for one to sixteen queries. Append two fields to each joint failure entry, an array of positive integer weights in outage order and the integer percentage assigned to the worst case (0 through 100). For example, append [90, 8, 2] and 25 for events [0, 1, 3]. This assigns 75% of the score to the weighted mean and 25% to the worst outcome. Weights express your scenario assumptions. They are normalized by their sum.

For each move limit the migrations array reports the best blended net score (saving), the blended gross value before movement (gross), movement cost, mean_net, worst_net and the smallest mask attaining that worst result. All amounts are exact fractions. Only worst_net is a lower bound across the listed events. The available_policy block describes full availability. At 100 the decision matches joint failure mode. At 0 it maximizes the weighted mean alone. Ties prefer fewer moves, lower cost and then lexicographic source order.

Proof. Outages disabling the same positions yield identical report choices, so their weights add and the smallest mask suffices for the worst-case witness. For each allowed assignment, optimize purchases independently after observing availability. Nonnegative coefficients ensure that these choices maximize both the mean and minimum for this assignment. Blend them, deduct movement cost once and maximize over feasible permutations within each limit. This enumerates the full decision space.

## Joint failure mode

Use `charge_loss_joint_failure` for one to sixteen entries. Append a fifth field to each migration entry, a list of one to 32 distinct integers from 0 to 255. Each integer represents one complete outage scenario. Bit 0 names dependency 1, bit 1 dependency 2 and so on. For example [0, 1, 2, 3] includes normal service, either failure alone and both at once. Only listed scenarios participate. An outage disables each position whose dependency mask intersects it. Unused bits have no effect. The first report remains available.

Read placements in destination order. The outage field gives the smallest mask attaining the worst gross saving for the chosen order. The assignment and its cost are fixed before the outage. Report purchases adapt after availability is known. No probabilities are assigned to outages. The available_policy field describes full availability.

Proof. Group events by disabled positions, retaining the smallest mask in each group. For every allowed permutation the disabled positions identify exactly which sources are lost. The optimized report value depends only on that subset, so reusing its value preserves all minima. Subtract the permutation cost once and maximize this minimum net saving over orders within each move limit. The identity is always feasible. Adding scenarios cannot raise the optimum. For a fixed order, a superset of failed dependencies can only remove choices, so adding a subset of an existing outage cannot reduce the value, though the witness mask can change.

## Single failure migration mode

Use `charge_loss_migration` for up to sixteen entries. Each is [placement query, dependency masks, scale, cost matrix]. Use one to six sources. The matrix has one row per original source and one column per destination. An integer x charges x/scale loss units, where scale is a positive integer. Costs must be nonnegative, with zero diagonal. JSON null prohibits a move. For example [100, [[0, 3], [null, 0]]] as the last two fields allows the first source to move to position two for 0.03 but prevents the reverse move. Hence swapping is infeasible.

Choose an assignment before the potential failure. Its cost is paid even if no report is purchased. The report fee cap is separate. Each placements row gives a move limit, original source order in destination order, actual move count, one worst dependency failure, gross saving, cost and net saving (saving). All three amounts are exact fractions. Ties prefer fewer moves, then lower cost, then earlier source order. An unaffordable first report returns no placements.

Proof. The original assignment is always feasible and costs zero. For each feasible permutation, cache the optimized report value for each subset of unavailable sources. Take the minimum over single failures as in placement mode and subtract the assignment cost once. The cost is fixed across failures, so this gives the exact worst net. Prefix maxima over move counts yield the best net for every limit. At most 720 permutations and 64 subsets are required per model.

## Free placement mode

Use `charge_loss_placement` with the same query and dependency masks as the shared dependency mode below. This exhaustive mode accepts 1 to 6 sources and up to 16 queries. A position retains its dependencies. Each source carries its own fee, fresh accuracy and copy behavior. Moving is free within a limit on the number of sources changing position. A swap moves two sources. Only use this model where every assignment is feasible.

For each model, available_policy describes full availability. Each placements row gives the largest expected saving guaranteed with up to limit moves and at most one failed dependency. The order lists one-based original source IDs in new position order. The failure field gives one worst dependency ID, even when all failures tie. Moves counts changed positions. An unaffordable first report yields no placements. To evaluate a failure, drop sources at positions using that dependency and replan after observing availability.

Proof. For every lost subset, cache the best conditional saving on each first outcome, allowing stopping, then average these savings, add the initial standalone net and allow skipping. Enumerating every permutation and every single dependency gives the worst value for each assignment. Removing options cannot improve the optimum, so this minimum covers no failure too. Keeping the maximum over assignments at each move limit is exact. Ties prefer fewer changes then the lexicographically earliest order. At six sources there are 64 subsets and 720 permutations.

## Shared dependency mode

Use `charge_loss_dependencies` in place of `charge_loss_outage`. Each list entry is [original outage query, dependency masks]. Supply one integer from 1 through 255 per follow-up source, including unaffordable sources. Dependency IDs 1 to 8 have values 1, 2, 4, 8, 16, 32, 64 and 128. Add the values of distinct dependencies needed by a source. For example [1,3] means both need dependency 1 and only the second needs dependency 2. Failure of any required dependency removes that source. The initial report is independent of these outages.

The guarantees below now count failed dependencies instead of lost slots. Only dependencies of affordable sources count. Each row reports failed IDs and the resulting unavailable affordable source indices. Witnesses prefer the fewest failures, then lexicographically earliest IDs. Multiple failures can overlap. The model assumes availability is known before purchasing and assigns no probability to a failure.

Proof. Enumerate every subset of the active dependency IDs in order of size. The union of affected slots defines the exact remaining choices. After each first outcome take the best surviving incremental gain or stop for zero. Average these two gains, add the first report's standalone net saving and allow skipping at zero. Keeping the minimum so far gives the optimum guaranteed against at most that many failures. At most 256 subsets occur, including full availability.

## Independent slot mode

Use `charge_loss_outage` instead of `charge_loss_source_menu` with the same inputs. Each source is a distinct slot. Assume unavailable slots are known before buying the first report, which remains available. The same outage applies to both results. Fees and accuracies remain fixed. This is a hypothetical stress test.

Each model includes the full available_policy below and guarantees for losing at most k affordable slots, from zero to all. Each saving is the minimum optimized expected saving, including the option to skip. The unavailable list is one smallest witness using original one-based indices. To recover its policy, omit those slots in SourceMenu and map remaining indices back in order. If none remain, use the stop plans after the first report when the saving is positive. first_zero is the smallest limit eliminating positive value, or null if absent. An unaffordable first report yields an empty curve and null first_zero.

Proof. Clip each branch gain at zero because stopping is free. Enumerate the two surviving maxima among zero and the original gains. For a pair of upper bounds remove exactly the union of slots exceeding either bound. Every outage induces such a pair, and this removal preserves both of its maxima while requiring no more losses. Loose bounds can only overestimate the resulting saving. Minimizing over all pairs and taking prefix minima therefore yields exact guarantees. For n affordable slots the scan costs O(n cubed) time and O(n squared) space after computing gains.

## Full availability

Use `charge_loss_source_menu` with the first twenty SecondOpinion inputs, a total report fee cap as a fraction and one to sixteen source records. Each source adds six integers encoding copy probability, accuracy when fresh and fee as numerator and positive denominator pairs. Example tail after the first twenty integers is `[3,10,0,1,7,10,0,1,1,2,1,1,1,5]`. The cap covers report fees only. Each possible purchase path must fit, even if rarely taken.

Each query returns the original baseline and two decisions, uniform then triangular. Infeasible planning returns an empty decision list. The immediate field lists optimal plans without reports as [A,B,x,y]. If the first fee exceeds the cap, net is null. Otherwise net is the expected saving from starting with an adaptive follow-up. Start only for positive net. Preselected gives the best nonnegative saving if the follow-up source must be selected before seeing the first result.

Branches are low then high. Each contains the fallback stop plans, the best incremental gain and all tied profitable follow-ups. A follow-up lists a one-based source number and the optimal plans for a low and a high second result. An empty outcome list means impossible. An empty follow-up list means stop. Follow the branches only when starting. Eligible lists the sources that fit the cap including the first fee.

For each outcome maximize conditional saving over eligible sources and stopping. Add half of each branch maximum to the single-report saving. There is no reservation fee or commitment to buy. Availability and price are fixed across outcomes. Inputs are assumptions. This tool does not identify copying or establish field reliability.

## One follow-up source

Use `charge_loss_second_opinion` with the 22 CopyRisk integers followed by four more. Supply the second report’s accuracy when fresh and its fee as numerator and positive denominator pairs. Accuracy must be between one half and one, inclusive. Fees must be nonnegative. Pay the second fee even if the result turns out to duplicate the first.

Each plan keeps its original fields. Read the final field for the new model and the preceding one for the equal-accuracy, equal-fee benchmark. Uniform and triangular results each contain three signed fractions for the net benefit of starting and the conditional benefits of rechecking after low or high. Act only for positive benefit. Then four flags identify minimum-cost plans after low-low, low-high, high-low and high-high, in that order. Unreachable outcomes have all flags false. Stop after one report using its original selection flags if continuation does not pay.

Given a first report with accuracy p, copying probability c and fresh second accuracy r, a disagreement has probability (1−c)[p(1−r)+(1−p)r]. On disagreement the first report is correct with probability p(1−r)/[p(1−r)+(1−p)r] when reachable. Equal odds apply only when the accuracies match. On agreement normalize p[c+(1−c)r] against (1−p)[c+(1−c)(1−r)]. Minimize posterior cost separately in each reachable outcome. Compare the conditional expected cost including the fee with stopping. The copy event is hidden and independent of the underlying side. Fresh errors are conditionally independent. This synthetic model does not measure reliability or certify a real system.

## Equal-source benchmark

Use `charge_loss_copy_risk` with the twenty LossRecheck inputs followed by a copy probability numerator and positive denominator. Use 0/1 for independent reports and 1/1 for a certain copy. The tool accepts a specified probability and does not infer copying from observations.

Read the final field for the adjusted decision. The preceding field keeps the independent benchmark. Both use the six outputs described below. Choose the initial report or a continuation only for positive net savings. On exact ties, stopping avoids extra work. The disagreement flag represents a fallback for an unreachable event when agreement is certain.

With probability c the second report repeats the first. Otherwise draw it independently conditional on the underlying side, at the same accuracy p. Copying is independent of side and first outcome. The analyst cannot see the copy indicator. Agreement has probability c+(1−c)(p²+(1−p)²). Divide cp+(1−c)p² by this probability for the posterior accuracy on agreement. Disagreement restores equal odds whenever possible. This model covers duplication only. It cannot establish evidence provenance or independence.

## Independent benchmark

Use `charge_loss_recheck` in place of `charge_loss_bid` with the same twenty inputs. Both reports concern the same underlying side of one half. Assume their symmetric errors are independent conditional on that side, with identical accuracy and fee. Do not apply this model to duplicate or correlated reports.

The last field gives uniform and triangular results in order. Each result contains three signed fractions followed by three booleans. The first fraction is the expected saving from starting with the option to recheck, after fees, relative to committing immediately. Start if positive. The next two are incremental savings from rechecking after a low or high report respectively. Recheck only when the corresponding amount is positive. Zero means tie. Use the three flags to choose a plan after two low reports, two high reports or disagreement. When stopping after one report, use the preceding field's flags. Without a report minimize A+B.

Given first-report accuracy p, confirmation has probability s=p²+(1−p)². Agreement raises posterior accuracy to p²/s. Disagreement restores equal odds. Compare the expected cost after a recheck plus its fee to stopping now. Add half of each positive continuation benefit to the original one-report net benefit. Empty frontiers remain empty.

Use `charge_loss_bid` instead of `charge_loss_accuracy`. Append four integers to each sixteen-input query. They give the numerator and denominator of report accuracy and then of its fee. For example [4,5,1,10] means 80 percent correct and a fee of one tenth cost unit. Accuracy is between one half and one inclusive. Fees are nonnegative and denominators positive. The fee is a separate information expense outside the plan budget.

The final field gives uniform and triangular model results in order. Each contains [maximum fee, net savings, decision, choose on low, choose on high]. Money values are reduced fractions. Read the first three once per frontier. A positive net means buy, zero means tie, and a negative net means skip. The two flags mark the best plans if the report is bought, including ties. Without it minimize A+B. Empty frontiers stay empty.

Assume symmetric independent reporting errors, unchanged feasible plans and risk-neutral costs. Both reports have probability one half. Average the optimal costs at their posterior means and subtract from the best fixed expected cost to get the maximum fee. Deduct the offered fee once to obtain net savings.

Use `charge_loss_accuracy` instead of `charge_loss_signal` with the same sixteen inputs. The last field on each row contains two pairs of accuracy intervals, uniform first and triangular second. Within each pair read low report then high report. Choose a plan whose inclusive interval contains the known accuracy p. Endpoints are reduced fractions. Null means never optimal. Equal endpoints indicate a single tie. The preceding field still describes a perfect report.

Assume the true side of one half is independently flipped with probability 1−p, the same on both sides, with p from 1/2 to 1. Each report is equally likely. The posterior mean weight is 1/2 plus or minus (p−1/2)/s, where s is 2 under uniform weights and 3 under triangular weights. Use minus for low. Since cost is affine, invert this map on each winning interval and intersect with [1/2,1]. At chance both reports give the same fixed decision. At perfect accuracy the earlier signal choices return. This analysis does not estimate accuracy or cover asymmetric errors.

Use `charge_loss_signal` instead of `charge_loss_value` with the same sixteen inputs. Before choosing, learn only whether w is below or above one half. The final field holds uniform and triangular results in order. Each contains [expected savings as a fraction, optimal below half, optimal above half]. All tied choices are marked. Read savings once per frontier and compare to the fee for this information. Existing full-information savings give the upper bound. No feasible choice yields an empty list.

Both signals have probability one half in each continuous model. Conditional means below and above one half are 1/4 and 3/4 for uniform weights and 1/3 and 2/3 for triangular weights. Because cost is affine in w, minimize at each conditional mean and average the two minima. Subtract that cost from the best fixed expected cost. Assume the signal is accurate and both quotes remain available.

Use `charge_loss_value` in place of `charge_loss_mix` with the same sixteen inputs. Every row adds the same decision summary [best fixed expected cost, uniform savings, triangular savings]. Each number is a reduced fraction [numerator, denominator]. Read once per frontier. Empty results mean no feasible choice. Compare savings to any extra cost of waiting, assuming plans and quotes remain available.

Both weight distributions have mean one half, so the cheapest fixed choice minimizes (A+B)/2. After observing w one can use the cheapest plan at w. On each winning interval integrate B+(A−B)w against the density. The first moment from 0 to x is x²/2 for uniform weights. For triangular weights it is 4x³/3 through one half and 2x²−4x³/3−1/6 thereafter. Subtract the summed cost from the fixed optimum. Savings cannot be negative because the fixed choice is always available. This model excludes changing quotes and delay penalties.

Use `charge_loss_mix` instead of `charge_loss_weights` with the same sixteen inputs. Each row retains its weight interval and adds two exact selection probabilities, uniform first and symmetric triangular second. Each probability is a reduced [numerator, denominator] pair. These are modeled shares, independent of observed user behavior.

For interval [l,h], uniform share is h−l. The triangular model favors balanced quotes. Its density rises linearly from zero to two at 1/2 and falls to zero at one. Its share is F(h)−F(l), where F(x) is 2x² up to 1/2 and 1−2(1−x)² above. Unsupported rows and isolated ties have zero probability. The intervals cover [0,1] with only endpoint overlaps for a nonempty frontier, so each column sums to one. Empty frontiers stay empty.

Use `charge_loss_weights` with `charge_mass` and the sixteen loss frontier inputs below. Each frontier row gains a final field giving the inclusive interval of first-quote weights w where that row minimizes wA + (1−w)B. Here A and B are its two costs. Each endpoint is a reduced [numerator, denominator] pair. Equal endpoints mean a tie at just one weight. Null marks a tradeoff that no weighted average selects. Retain these rows for decisions with independent spending limits.

For increasing first costs and decreasing second costs the crossing of (a,b) and (c,d) occurs at (b−d)/(b−d+c−a). A middle plan needs a weight no larger than its left crossing and no smaller than its right crossing. If those bounds conflict, discard it from the lower hull and compare the new neighbors. Keep equal crossings. Each plan enters and leaves at most once, giving linear additional work and storage. Cross products preserve exact ordering.

Use `charge_loss_frontier` with `charge_mass`. Supply the sixteen inputs for loss ratio below. Each result contains baseline counts and a list of [first cost, second cost, extra transfers, added receiving capacity per destination, success counts]. Both quotes must fit the cap. An empty list means no shared plan reaches the target. A zero-cost row means no upgrade is needed.

Plans appear in increasing first cost and strictly decreasing second cost. For equal cost pairs keep the fewest transfers. Any plan with both costs at least as large as another and one strictly larger is omitted. Only the least feasible receiving increase for each transfer count can survive because both prices are positive. After any success, later transfer counts at the same or higher receiving levels are dominated. Scan downward, sort by both costs then transfers, and keep each new minimum second cost. The scan makes at most 2B+3 success checks including baseline for cap B. Sorting takes O((B+1) log(B+2)) time.

Use `charge_loss_ratio` with `charge_mass`. Supply the sixteen integers described for loss regret below. Choose one plan meeting the success target and spending cap under both quotes. Minimize the larger ratio of actual cost to the minimum achievable under that quote alone, then the larger actual cost, then extra transfers. Return the same counts and plan format as loss regret. Null means no shared plan works.

If the baseline works, take it at zero cost without division. Otherwise both minimum costs L and H are positive. For costs A and B, minimizing max(A/L,B/H) is equivalent to minimizing max(AH,BL). The common positive denominator LH preserves order and ties. Both products increase with either capacity. The monotone search below therefore still applies.

Use `charge_loss_regret` with `charge_mass`. The sixteen inputs have the loss hedge format below. Select one plan meeting the success target and cap under both quotes. For each quote compute the cheapest target-reaching cost if that quote were known in advance. Regret is the chosen cost minus that minimum. Minimize the larger regret, then the larger actual cost, then extra transfers. The output uses the same counts and plan format as loss hedge. Null means no shared plan exists.

For each transfer count the smallest feasible receiving increment dominates all larger ones because both prices are positive. Increasing transfers can only improve feasibility. A previously successful receiving level with fewer transfers dominates the same or higher levels later. Two single-quote searches and one descending shared search suffice. Identical quotes recover the single-quote optimum.

Use `charge_loss_hedge` with `charge_mass`. Append two positive integer prices for a second quote to the fourteen loss tariff inputs below. Each quote prices one transfer and one extra receiving slot across all eligible destinations together. The plan must fit the cap under both quotes. Both capacities are guaranteed before losses.

Each answer gives [baseline counts, plan]. A plan is [extra transfers, extra receiving per destination, counts]. Counts give successful and total subsets. Null means no jointly affordable plan reaches the target. Minimize the larger of the two total costs, breaking ties toward fewer transfers. A single quote applies to the whole plan.

For increasing transfer counts, take the smaller of the two affordable receiving limits, skipping any count at or above an earlier success because both prices are positive. Descend to the first failure. Smaller receiving counts fail by monotonicity. Budget B permits at most B+1 failures and B+1 successes plus the baseline. Identical quotes reproduce the single-quote optimum.

Use `charge_loss_tariff` with `charge_mass`. Append two positive integers to the twelve loss split inputs below. The first prices one extra transfer. The second prices one additional receiving slot across all eligible destinations together. Both upgrades are guaranteed before losses. No payment is made.

Each result is [baseline counts, plan]. A plan is [extra transfers, extra receiving per destination, counts]. Counts are [successful subsets, total subsets]. Null means no affordable plan reaches the target. Minimize weighted cost and break ties toward fewer transfers.

For increasing transfer counts, test the largest affordable receiving increment below any previously successful one. Larger or equal receiving increments would cost more than that earlier success. Reduce receiving capacity until the first failure, after which smaller values fail by monotonicity. For cap B and prices u and v this uses at most floor(B/u)+1 failures and floor(B/v)+1 successes plus the baseline.

Use `charge_loss_split` with `charge_mass`. Append a total budget from 0 through 256 to each eleven-integer loss joint query below. Each extra transfer counts as one unit. A one-slot increase across all eligible destinations together counts as one unit. Both increments are guaranteed before losses. Each labeled loss subset is equally likely.

Each result is [baseline counts, plan]. Counts are [successful subsets, total subsets]. A plan is [extra transfers, extra receiving per destination, counts]. Null means no split within budget reaches the target. Minimize the sum, breaking ties toward fewer transfers. Equal unit costs are a modeling choice.

For each increasing transfer count, start at the remaining budget or one less than the last passing receiving count, whichever is smaller. Larger receiving counts cannot improve that earlier plan. Reduce receiving capacity until the first failure. Smaller values then fail too because added capacity preserves feasible replans. This takes at most B+1 failures and B+1 passes for budget B.

Use `charge_loss_joint` with `charge_mass`. Use the same eleven integers as the loss deadline query below, fixing the round at N. Each missed subset is equally likely given b losses. Extra capacity is guaranteed before losses and is never at risk.

Each answer gives [baseline counts, minimum kits, counts one kit below, counts at minimum]. A kit adds one guaranteed transfer and one guaranteed receiving slot per eligible destination. Counts are [successful subsets, total subsets]. Zero kits has no predecessor. If impossible the minimum and final counts are null and the preceding counts describe saturation.

Every feasible replan remains available at greater capacity. Thus success counts never decrease and an integer binary search yields the minimum. With W units of movable weight, at most W can move in total and at most W can arrive at any one destination. At base capacity W that axis saturates, giving a finite impossibility check. Each axis needs at most one saturation test and ceil(log2(max(1,W))) bisections. All threshold comparisons use integer products. No real-world loss rates are assumed.

Use `charge_loss_topup` with `charge_mass`. Use the same eleven integers as the loss deadline query below, fixing the round at N. Each missed subset is equally likely given b losses. Extra capacity is guaranteed before losses and is never at risk.

Each answer gives [baseline counts, transfer option, receiving option]. Options are independent. A count pair is [successful subsets, total subsets]. An option gives [minimum extra units, counts one unit below, counts at minimum]. If no increase is needed, the middle entry is null. If that option alone cannot work, the output is [null, counts at saturation, null]. A receiving increase applies equally to each eligible destination. The two unit types are not interchangeable.

Every feasible replan remains available at greater capacity. Thus success counts never decrease and an integer binary search yields the minimum. With W units of movable weight, at most W can move in total and at most W can arrive at any one destination. At base capacity W that axis saturates, giving a finite impossibility check. Each axis needs at most one saturation test and ceil(log2(max(1,W))) bisections. All threshold comparisons use integer products. No real-world loss rates are assumed.

Use `charge_loss_deadline` with `charge_mass`. Insert the exact loss count b immediately after the round limit N in the ten-integer loss tolerance query below. Require 0 <= b <= 2N, N <= 2048 and a positive probability p/d <= 1. Supply 1 to 256 queries. Planning starts at ceil(b/2), the first round with enough opportunities for b losses.

Read each answer as [earliest passing round, counts immediately before it, counts at that round]. Each pair is [successful subsets, total subsets]. If no round passes, the result is [null, counts at N, null]. If the first possible round passes, the preceding pair is null. Equality passes.

Proof. Give all opportunities a random order and mark the first b as lost. Insert the two new opportunities at uniformly random distinct positions, preserving the relative order of all old ones. The resulting order is uniform. An old surviving opportunity remains a survivor because its rank cannot fall. Thus neither type of surviving capacity decreases. A feasible replan remains feasible. Averaging proves that success probability is nondecreasing for fixed b. Binary search finds the first crossing using exact cross products. The conclusion assumes uniformly chosen loss subsets, fixed targets, nonnegative gains and replanning. It does not extend to arbitrary loss processes.

Use `charge_loss_tolerance` with `charge_mass`. Take the first eight integers of a loss share query, ending with n. Replace the loss count with numerator p and denominator d, where 0 < p <= d. All inputs are nonnegative integers. Use 1 to 256 queries and at most 2048 rounds.

For each missing-weight group and query the output is [largest passing loss count, counts there, counts at the next loss count]. Counts are [successful subsets, total subsets]. A limit of -1 means even zero losses fail. A null pair marks an out-of-range neighbor. Equality passes.

Proof. Randomly order all 2n distinct increments. The first b form a uniform subset. Losing the next increment can only remove capacity. Any plan that succeeds after that loss was already possible before it. Averaging over permutations proves success probability cannot rise with b. Binary search therefore finds the boundary in at most ceil(log2(2n+2)) probability evaluations. Integer cross products avoid rounding. This model assumes uniform subsets conditional on the loss count and permits replanning. It makes no estimate of actual loss frequency.

Use `charge_loss_share` instead of `charge_loss_window` with the same nine integers. Use 1 to 256 queries and at most 2048 rounds. For each missing-weight group and query the pair is [successful subsets, all subsets]. Divide to obtain the conditional success probability. Counts are intentionally unreduced.

Choose b of 2n distinct opportunities uniformly without replacement. Given x missed transfer increments, the remaining b minus x losses occur on receiving increments. There are C(n,x) C(n,b-x) ways to do so. The feasible window below is inclusive. Sum these counts over it, advancing each term by the exact ratio (n-x)(b-x)/((x+1)(n-b+x+1)). The denominator is C(2n,b). This adds linear time in the window width. At n=2 and b=2 a sole feasible split at x=1 succeeds in four of six subsets. This synthetic model assumes replanning and equally likely subsets. It cannot estimate real failure rates without data.

Supply `charge_loss_window` with `charge_mass` as the only query mode. Append the exact loss count b to the eight-integer loss budget query. All entries must be nonnegative integers, with b no larger than twice the deadline n. Each round offers one transfer and one receiving increment. Each can be lost separately. Transfers can be replanned after losses are observed.

Each answer is null if no split meets both targets. Otherwise [L,H] gives the inclusive range of missed transfer increments. For any integer x in this range, b−x receiving increments may be missed. This is a feasible set and does not assume equal probabilities for the different splits.

For outcomes 0,1,5 with weights 1,1,4, query [1,1,4,2,1,1,1,2,2] returns [1,1]. Losing one increment of each type leaves three transfers and two receiving slots per destination. Either extreme fails. Relying on just the two endpoints could miss the solution.

Proof. The physical domain is max(0,b−n) through min(n,b). Each residual tail is a maximum of affine functions of x. Weighted excess is a nonnegative sum of these tails. Clipping each shortfall at zero preserves convexity. Their sum is used only to locate simultaneous zeros. Its forward differences are nondecreasing. Binary search for the first nonnegative difference, taking the final index if none exists, gives the leftmost minimum. A positive minimum rules out feasibility. Otherwise a second search finds the final zero. The algorithm uses O(m log(n+2)) arithmetic on m distinct outcomes.

Supply `charge_loss_budget` with `charge_mass` and no other query mode. Each query is [threshold, allowed failed weight, allowed excess, initial transfer capacity, initial receiving room per destination, transfer increment, room increment, deadline rounds]. All are nonnegative integers. Each round supplies two increments. Losing both costs two losses. Transfers can be replanned after observing losses.

Null means failure even with no losses. Otherwise the answer is [guaranteed losses, counterexample]. A null counterexample means every increment may be lost. A counterexample lists [lost transfer increments, lost room increments, failure gap, excess gap] for one additional loss. Transfer-heavy endpoint first breaks ties. This is a worst-case guarantee, not a probability.

Example with weights 1,1,4 at 0,1,5 and query [1,1,4,2,1,1,1,2] returns [1,[2,0,1,4]]. One loss leaves both goals achievable. Missing both transfer increases leaves two excess-weight units above threshold, one more than allowed, with weighted excess 8 instead of 4.

Proof. With n rounds and b losses, transfer losses range from max(0,b-n) to min(b,n). Each residual tail is a maximum of affine bounds in the split. Excess sums these tails with nonnegative coefficients, so both clipped gaps are convex and their maxima occur at endpoints. More losses cannot improve the guarantee, allowing binary search from 0 to 2n. The first failing split proves maximality. Complexity is O(m log(n+2)) arithmetic for m finite outcomes.

Use `charge_resilient` alongside `charge_mass` as the only query mode. Append one nonnegative integer B to each seven-integer rounds query. Each round offers one transfer increment and one receiving increment. Up to B individual increments may fail across both types and all rounds. Losing both in the same round costs two. Transfers may be replanned once the losses are known.

The answer is [first guaranteed round, preceding worst [failure gap, excess gap]]. The two worst gaps may come from different loss patterns. Round zero has null preceding gaps. A null answer means no guarantee is possible. For weights 1,1,4 at outcomes 0,1,5, query [1,1,4,2,1,1,1,1] returns [2,[1,4]]. The no-loss result is one round.

Proof. At n rounds, use all min(B,2n) losses since losing more cannot help. For each outcome cutoff the remaining tail is the maximum of zero, original tail minus transfer budget and original tail minus receiving room times the count of lower destinations. Each is affine in the loss split before taking the maximum. Weighted excess sums these convex tails with nonnegative interval widths. Taking a nonnegative gap preserves convexity. Thus each worst gap occurs at an endpoint, with as many losses as possible assigned to either type first. Additional rounds cannot reduce guaranteed capacity. At W+B rounds each increasing resource covers all W finite units even in the worst case. Binary search uses O(m log(W+B+2)) arithmetic for m outcomes. Missing weight remains fixed.

Use `charge_rounds` with `charge_mass` to model repeated upgrades. Supply a nonempty list of [threshold, allowed failed weight, allowed weighted excess, initial transfer budget, initial room per destination, transfer gain per round, room gain per round]. Use nonnegative integers. Do not combine other query modes.

Each answer is [minimum rounds, resulting transfer budget, resulting room per destination, previous [failure gap, excess gap]]. A null previous pair means no upgrade is needed. A null answer means the two targets cannot both be reached at these rates. Missing weight stays fixed. These are synthetic planning calculations. They do not modify the source or forecast elapsed time.

For weights 1,1,4 at outcomes 0,1,5 and query [1,1,4,2,1,1,1], the result is [1,3,2,[1,4]]. Either zero gain alone here would leave a shortfall. Both gaps are nonincreasing since every earlier feasible transfer remains available. At most W finite units can move, so each growing budget saturates by W rounds and constant budgets never change. Binary search therefore finds the first feasible round with O(m log(W+2)) arithmetic for m distinct outcomes. The preceding gaps certify minimality.

Use `charge_shares` alongside `charge_mass` with the same queries as `charge_gap`. Do not combine the two fields. Each answer has two rows, first failed weight, then weighted excess. Each row is [current gap, gap without transfer limit, gap without destination cap, gap without either limit, twice the transfer share, twice the receiving share]. Divide the final two entries by two. The shares split the avoidable gap using the average gain from removing each limit first and second. This symmetric convention describes modeled constraints, not causal effects. Missing outcomes stay fixed and support cannot expand.

For weights 1,1,4 at outcomes 0,1,5 with query [1,1,4,2,1], relaxing either constraint alone leaves both gaps unchanged. Relaxing both closes them. The result is [[1,1,1,0,1,1],[4,4,4,0,4,4]]. Failure shares are one half each, excess shares are two each.

Let A,B,C,D be the first four entries. The doubled shares A−B+C−D and A−C+B−D are nonnegative by monotonicity and sum to 2(A−D). The residual D may be positive. Total finite weight bounds any useful transfer or receiving capacity, so four linear scans suffice even with very large integer weights. Earlier requests remain available.

Use `charge_gap` alongside `charge_mass` instead of other mass analyses. Each query is [limit, allowed failed weight, allowed weighted finite excess, maximum total weight moved, extra capacity per observed finite destination]. The result is [least failed weight, least excess, additional failure allowance needed, additional excess allowance needed]. A pair of zero gaps means both budgets hold for some redistribution. Missing weight stays fixed. The results describe hypothetical weights only.

For weights 1,1,4 at outcomes 0,1,5 and query [1,1,4,3,1], only two units can move below or onto 1. The answer is [2,8,1,4]. Raising destination capacity to 2 gives [1,4,0,0].

At a threshold x, let T be the original weight above x and D count observed finite destinations at or below x. At most min(T, total move limit, D times destination capacity) units can cross down. Pair descending original units with ascending receiving slots, stopping before a nondecreasing move or when the transfer budget runs out. For every threshold the first such pairs cross down, simultaneously attaining all these bounds. The minimized failure count adds missing weight at the requested limit. The minimized excess sums remaining finite tails over integer thresholds from the limit through the largest outcome minus one. Grouping identical cuts gives linear arithmetic work in distinct sorted outcomes and constant extra space per query. The two gaps are the nonnegative parts of those minima minus the allowances. The earlier request forms remain available.

Use `charge_plan` in place of `charge_room`, alongside `charge_mass`. The query is [limit, allowed failed weight, maximum finite excess, maximum transferred weight]. The answer is [minimum extra room per finite destination, least moved weight at that room, final failed weight, final excess, moves]. Moves are [source outcome, destination outcome, weight]. Null means infeasible. No original records change.

For weights 1,1,4 at 0,1,5 and query [1,1,4,4], room two suffices. Move two units from 5 to 0 and one to 1. The answer is [2,3,1,4,[[5,0,2],[5,1,1]]]. Using all four transfers could lower excess further. This interface stops at the first feasible transfer count.

For any cut let T count finite weight above it and D count destinations at or below it. At most min(T,k,rD) units cross down with transfer limit k and room r. Matching descending source units to ascending slots attains this simultaneously for every cut. Above the query limit each remaining tail is max(0,T-k)+max(0,min(k,T)-rD). Summing the first part over unit cuts gives base excess B. The signed second terms decrease with the cut, so their positive sum is their largest prefix sum including zero. For every prefix require r times the sum of D to be at least B minus allowed excess plus the sum of min(k,T). Take the largest rounded-up bound including the failure constraint, rejecting impossible zero denominators. Group repeated cuts by width. At that room every prefix of the transfer ordering is optimal for its length. Compute the first feasible prefix by whole blocks with constant gains. This takes linear arithmetic work per query in sorted distinct outcomes. Earlier request forms remain supported.

Add `charge_room` alongside `charge_mass` with a nonempty list of [limit, allowed failed weight, maximum weighted finite excess, maximum weight moved]. Use nonnegative integers. Omit other optional mass analyses. For each query the answer is [minimum extra capacity per distinct observed finite value, best failed weight, best excess] or null if impossible. These are sensitivity calculations on scenario weights. Missing weight is fixed.

For weights 1, 1 and 4 at outcomes 0, 1 and 5, query [1,1,4,3] gives [2,1,4]. Three units must leave 5. Two destinations can take them at capacity two each. Reducing the move budget to two makes this impossible.

At a cut x let T be finite weight above x and D the number of observed finite values at or below x. With move budget k and allowance r, at most min(T,k,rD) units can cross downward. Pair the largest source units with the lowest destination slots until k moves or the first pair that would not decrease the outcome. For every cut the first min(T,k,rD) pairs cross it, attaining all tail minima together. The failure count adds missing weight at the limit. Summing finite tails over integer cuts starting there yields excess. The algorithm groups equal tails by interval width and binary searches r by monotonicity. With n distinct finite outcomes and W finite weight the work per query is O(n log(2+min(k,W))) without expanding weights. Earlier request forms remain available.

Add charge_capped to a charge_mass request without repair, margin, shift, fit, overrun, quantile or tail options. Supply a nonempty list of nonnegative integer quadruples [limit, allowed failed weight, allowed weighted excess, maximum extra weight per distinct finite outcome]. A zero cap freezes the distribution. Each report in [total weight, reports] contains [fixed infeasible weight, answers in input order]. Null means impossible. Otherwise the answer is [minimum moved weight, final failed weight, final excess, moves]. Each move gives [source value, destination value, weight]. Failed weight includes infeasibility. Excess excludes it. This models hypothetical redistribution only.

Both penalties are nondecreasing in outcome. For any number of transfers the greatest possible saving is bounded by removing the highest available units and filling the lowest available destination slots. This pairing attains both bounds simultaneously until the pointers meet. From there no positive improvement is possible. Within a block the unit saving is constant. Take the larger of the failure deficit and the rounded-up excess deficit divided by unit saving, subject to supply and room. Every unfinished step exhausts one end, giving linear time in distinct outcomes per query.

Example with weights 1, 1 and 4 at values 0, 1 and 5. Query [1,2,8,1] moves one unit from 5 to 0 and one from 5 to 1. Query [1,1,4,1] is impossible. Without the new field, the preceding interface remains available.

Add charge_repair to a charge_mass request without margin, shift, fit, overrun, quantile or tail options. Supply a nonempty list of nonnegative integer triples [limit, allowed failed weight, allowed weighted excess]. Output is [total weight, reports]. Each report contains [fixed infeasible weight, answers in request order]. Null means impossible. Otherwise the answer is [minimum moved weight, final failed weight, final excess, moves]. A move gives [source value, destination value, weight]. Infeasible cases count as failures and contribute no finite excess. This is a hypothetical redistribution of scenario weights on the original finite support. It does not change records or establish operational feasibility.

Both penalty functions are nondecreasing. For any transfer budget, redirecting the largest outcomes to the lowest observed value minimizes both penalties simultaneously. Exchanging a lower source for a higher one cannot increase either penalty. When every value exceeds the limit, failed weight is immutable. Otherwise each moved failing unit removes one failure. Within each source block take the larger of the required failure reduction and the ceiling of the excess deficit divided by unit saving, bounded by available weight. The first passing prefix is minimal. Each query is linear in the distinct outcomes.

Example with outcomes 2 and 5 of weights 3 and 2 and one infeasible unit: [3,2,2] returns [1,2,2,[[5,2,1]]]. Without the new field, the preceding interface remains available.

Add charge_margin to a charge_mass request without shift, fit, overrun, quantile or tail options. Each [limit, excess budget] pair contains nonnegative integers. Supply a nonempty list. Output is [total weight, reports]. Each report gives [fixed infeasible weight, answers in input order]. Each answer gives [minimum transferred weight, worst excess one step earlier, worst excess at breach]. A current breach gives [0,null,current excess]. An unreachable breach gives [null,maximum excess,null]. A budget met exactly still passes. Only finite outcomes contribute to excess.

Moving one unit from v to the highest observed finite outcome h increases excess by max(h−limit,0) minus max(v−limit,0). Taking sources in ascending order maximizes each successive gain. No other destination can improve one. Thus the first prefix above budget proves minimality. Divide the remaining allowance by the next gain and take the integer part plus one to handle an entire block in constant time. Each query takes linear time in distinct outcomes. With finite outcomes 2 and 5 of weights 3 and 2, query [3,6] gives [2,6,8]. This measures redistribution sensitivity on a fixed support. Without the new field, the preceding interface remains available.

Add charge_shift to the charge_mass input without fit, overrun, tail or quantile fields. Supply a nonempty list of [limit, transfer budget] pairs of nonnegative integers. The stress model may move up to that many units of feasible weight anywhere on the original finite support. Infeasible weight is fixed. Output is [total weight, reports]. Each report contains [infeasible weight, answers in request order]. Each answer gives [maximum failed weight including infeasibility, maximum finite weighted excess, weight moved by the canonical construction]. The last field may include moves that leave both scores unchanged. Equality passes.

Transfer from the lowest outcomes first to the highest. For any nondecreasing score the largest destination maximizes gain and the smallest available source minimizes lost score. The same construction therefore maximizes both strict threshold failures and positive excess. For outcomes 2 and 5 with weights 3 and 2 and infeasible weight 1, query [3,2] yields [5,8,2]. Each query visits each distinct value once. The stress model does not claim every redistribution corresponds to a physical schedule. Without the new field, the preceding interface remains available.

Add charge_fit to the charge_mass input without overrun, tail or quantile fields. Supply a nonempty list of [allowed failed weight, allowed weighted excess] pairs of nonnegative integers. Output is [total weight, reports]. Each report contains [infeasible weight, minimum limits in request order]. A limit is the smallest nonnegative integer meeting both budgets. Infeasible weight always counts as failed and adds no finite excess. Null means even that weight exceeds the failure budget. Zero is a valid limit.

For example, outcomes 2 and 5 with weights 3 and 2 and infeasible weight 1 require limit 4 for budgets [3,2]. At 3 the excess is 4. At 4 it is 2. Both failure weight and excess decrease or stay fixed as the limit rises. Search sorted outcomes including zero for the first passing endpoint. Within the preceding interval the failure weight is constant and excess falls by the finite failed weight per step. If that failure weight is affordable, ceiling division gives the first passing step. Otherwise only the endpoint can pass. Preprocessing is linear in distinct outcomes and each budget uses logarithmic search. Without the new field, the preceding interface remains available.

Add charge_overrun to the charge_mass input without tail or quantile fields. Supply a nonempty list of nonnegative integer limits for selected peak pace. Output is [total weight, reports]. Each report contains [infeasible weight, answers in request order]. Each answer gives [weight failing the limit including infeasibility, finite weight strictly above the limit, weighted sum of finite excesses]. Equality passes. For example, finite outcomes 2 and 5 with weights 3 and 2 and infeasible weight 1 give [3,2,4] at limit 3. Divide the last number by the second for mean excess among finite breaches only when that weight is positive.

For each limit t, binary search for the first value strictly greater than t. Over that suffix sum w(v−t) as sum(wv) − t sum(w). Two suffix arrays take linear space and time to build and each query takes logarithmic time in the number of distinct finite outcomes. No infeasible case receives an invented penalty. Without the new field, the preceding interface remains available.

Add charge_tail to a charge_mass request without charge_quantiles. Supply a nonempty list of integer fraction pairs [p,q] with 0 < p ≤ q. Output is [total weight, reports]. Each report contains [infeasible weight, pairs in request order]. Each pair gives the mean of the highest p/q fraction of selected peak pace across all outcomes and conditional on feasibility. Each finite mean is a reduced [numerator, denominator]. Any infeasible weight makes the first mean null because the upper tail includes an unbounded outcome. An empty feasible set makes both null.

For feasible weight n, take n p units from the largest values downward after scaling weights by q. Exchanging selected lower units for available higher ones never decreases the sum, proving maximality. Divide by n p. This takes linear time per fraction in the number of distinct values and never expands weights. Fractions describe only the supplied model. Without the new field, the preceding interface remains available.

Add charge_quantiles to a charge_mass request. Supply a nonempty list of integer fraction pairs [p,q] with 0 < p ≤ q. Output is [total weight, reports]. Each report contains [infeasible weight, pairs in request order]. Each pair gives the selected peak pace quantile first with infeasible weight ranked above all finite outcomes, then conditional on feasibility. Null means the requested rank is unreachable or the conditioning set is empty. Zero is a valid finite answer. Duplicate and unsorted levels retain their positions.

For denominator weight n, the first cumulative weight reaching ceil(n p/q) gives the smallest value covering that fraction. Binary search the cumulative weights once per rank after building the distribution. Integer arithmetic avoids floating-point errors at exact boundaries. Probabilities describe only the input model. Without the new field, the preceding interface remains available.

Add charge_mass to a charge_curve request. Supply a nonempty list of [low,high,weight] integer triples. Give every integer in each closed range a positive weight. Overlapping weights add. Limits must lie between zero and charge_limit inclusive.

The result is [total weight, reports]. Each report is [infeasible weight, sorted pairs of [selected peak pace, weight]]. There is one report. Divide any weight by total weight for its exact probability under the supplied assumptions. Each report sums to the same total. No empirical probabilities are inferred.

Each band adds its weight at low and subtracts it at high+1. The prefix area therefore counts weighted integers strictly below a boundary. Subtracting areas at the two boundaries of each decision interval gives its mass without expanding the range. For B bands and K decision intervals this adds O((B+K) log(B+1)) work for interval weights, plus histogram updates and sorting. Without the new field, the preceding interface remains available.

Set charge_curve to true in the full motion_price example below. The upper bound is charge_limit. Output rows [low, high, plan] cover every integer from zero through that bound, including both endpoints. Each plan is the complete ordinary answer at that limit, including null for infeasibility where applicable.

Only the resource bound changes. Each higher limit admits every previously feasible choice, and the objective and tie order are fixed. If both endpoints select the same plan, no intermediate winner could displace it without also winning at the upper endpoint. This holds componentwise for vector answers. Bisect only intervals with distinct endpoints and merge adjacent identical answers. For k changes through U, at most O(1 + k log(U+1)) planner evaluations are needed, also bounded by U+1. Large numbers of distinct plans can still be expensive. Without the new field, the preceding interface remains available.

Add motion_price [a,b] to quality_first with nonnegative integer coefficients. Minimize loss + a times pace + b times pace squared. Break ties by loss, charge, pace and width. The penalty does not consume the charge budget. Nonnegative coefficients preserve dominance of slower, lower-loss paths. Without the new field, the preceding interface remains available.

Set quality_first to true in a charge_limit request. Compare affordable paths by loss, total charge, speed and widening, in that order. Return the original charge-first output layout or null if unaffordable. For a fixed widening any path dominated in speed and loss cannot win. Positive widening prices allow searching only admission thresholds. Stop only when the widening charge alone exceeds the budget because an expensive later path can still have lower loss. Without the new field, the preceding interface remains available.

Add width_step, a nonnegative integer, to a charge_limit request. The first expansion unit costs the base widening price. Each further unit costs width_step more than the preceding one. Width w therefore adds a surcharge of width_step times w(w-1)/2. Charges remain monotone between admission thresholds, and the same threshold search stays exact. Return the combined price in the previous format. Without the new field, the preceding interface remains available.

Add charge_limit, a nonnegative integer, to a crop request with loss_price. Return null if the minimum combined price exceeds the limit. A pixel position enters its strip when the widening first covers its signed projection error. Between consecutive such thresholds the permitted positions stay fixed and widening only costs more. Testing zero and these thresholds is sufficient. Non-anchor pixels may contribute extra thresholds but cannot remove a solution. Without the new field, the preceding interface remains available.

Add a positive integer loss_price to a pace_cost request. Charge the path loss times this price in addition to speed and expansion. Keep all three hard limits. Return the previous format with the combined charge. Ties prefer lower speed, then smaller expansion and loss. For every expansion inspect the nondominated speed and loss pairs. Positive prices exclude any dominated pair. Stop once widening alone exceeds the best total. Runtime scales with the number of expansions explored, so use modest limits. Without the new field, the preceding interface remains available.

Add pace_cost as two positive integer prices for one speed unit and one expansion unit respectively to a pace_limit request. Return [total charge, speed, [expansion, path result]] or null. At each feasible speed the smallest expansion minimizes charge. Visit speeds in order and stop when speed alone costs at least the incumbent. Equal charges prefer slower movement. Use moderate speed limits since search is linear in the explored range. Without the new field, the preceding interface remains available.

Add pace_limit to a slack request. The tightest of pace_limit and the speed element of slack bounds the search. At the first feasible speed use the least corridor expansion, then the previous path criteria. The new field must be a nonnegative integer. A successful result is the minimum limit followed by the complete plan at that limit. Return null when unreachable. Increasing the limit preserves every earlier feasible option, so binary search can discard the lower half after failure. Without this field the previous interface is unchanged.

Add slack as [maximum widening, maximum speed parameter, maximum loss] with nonnegative integers. Return [minimum widening, best eligible frontier row] or null if infeasible. Expand every non-null strip by the same integer on each side in its linear expression units. These are not Euclidean distances. Hard fences, islands and other constraints stay fixed. Widening retains all prior paths. Binary search on this monotone feasibility test gives the least widening. Among rows within both caps choose lowest loss.

Add corridors, one null or [a,b,low,high] per frame. All four entries are signed integers, a and b cannot both vanish and low cannot exceed high. Admit only origins satisfying low <= a*x + b*y <= high. This intersects fences and islands. Equal bounds impose a line. The constraint is local so the same motion recurrence is exact. An empty frontier means no sampled path is feasible. This does not test interpolation.

Add islands to a crop request. For each frame provide null for unrestricted placement or a list of inclusive origin boxes in fence format. The union of boxes is intersected with the existing constraints. An empty list disables all origins on that frame. Box overlap carries no additional weight. Only sampled frame positions are constrained. No guarantee applies to interpolated positions between frames. Testing the union before admitting each state keeps the transition optimum exact.

Add fences to the crop object, one null or inclusive [minimum x, minimum y, maximum x, maximum y] rectangle per frame. Use ordered nonnegative integers. Coordinates refer to the crop origin. Only positions also satisfying all other constraints are eligible. An empty intersection returns an empty frontier. Removing prohibited positions before each transition preserves the exact minimum over remaining paths. Speed limits still apply between frames.

A guide can now be [x,y,xPrice,yPrice,xRadius,yRadius], all nonnegative integers. Inside the inclusive rectangle around the requested origin there is no steering cost. Outside, each axis pays its price times excess distance beyond its radius. This local penalty leaves the predecessor minimum unchanged for a fixed destination. Four fields imply zero radii. This plans coordinates only.

Add guides to the crop and motion object. Use one entry per frame, either null or [preferred x, preferred y, horizontal fee, vertical fee] with nonnegative integers. The preferred position is the crop origin and can be outside the feasible region. Pay the axis fees times the absolute coordinate errors in addition to ordinary loss. The second output column includes all penalties. This guides a crop without forcing it into an excluded region. Omit guides for the original interface.

Supply an object with crop holding a supported array below and motion holding [horizontal price, vertical price]. Both prices are nonnegative integers. The objective adds the price per pixel of absolute displacement on each axis, including cuts. Hard limits and holds still apply. The second output column is combined loss. Zero prices or a bare array recover the original planner. Two directional sliding minima per axis account for travel without enumerating all predecessor pairs.

Input [width, height, list of hole ceilings, aligned frames, rules, grids, ticks, horizontal scale, vertical scale, cuts]. Supply one [horizontal stride, vertical stride, x offset, y offset] list per frame in order. Supply one nonnegative integer ceiling per frame. Enforce each separately while minimizing total holes. Strides are positive integers. Each integer offset is nonnegative and strictly below its stride. Top-left coordinates must equal their offsets modulo the respective strides. Provide one boolean per consecutive frame pair. True resets motion limits for that transition by admitting every predecessor. All frames still contribute holes and obey their own rules. Give one strictly increasing nonnegative integer timestamp per frame. At integer speed r, each axis may move up to r times its positive integer scale times elapsed ticks in pixels. At the largest frame dimension every transition is possible between valid positions since scales and intervals are at least one. Dimensions are positive fitting integers, ceilings and pixel counts are nonnegative integers. Zero coverage is a hole. Each frame has one rule [required rectangles, excluded rectangles]. Either list may be empty. Each entry is an in-bounds zero-based [left,top,right,bottom] rectangle with exclusive right and bottom edges and positive area. The crop must fully contain every required rectangle and avoid every pixel of every excluded rectangle. Conflicting requirements yield no path. Touching edges are allowed. The tool plans coordinates only and does not modify the input. Output [minimum integer speed multiplier, total holes, path of zero-based top-left coordinates] at the first feasible speed and every strict improvement. Tied paths prefer smaller coordinates from last frame backward. No feasible path gives [].

Apply the current frame’s offsets before comparing pixel coordinates with the previous frame. Mark off-grid origins infeasible before propagating the path costs. For each required rectangle, intersect allowed horizontal starts with [right minus width, left] inclusive, and apply the same construction vertically. An excluded rectangle blocks crop starts from left minus crop width plus one through right minus one, and similarly vertically. Clip those ranges and add their four signed corners to a difference grid. Two prefix scans recover overlap counts. Reject positions intersecting any exclusion or exceeding the defect cap. Summed areas and sliding minima compute optimal paths at a fixed speed. Larger speeds can only add paths, allowing binary search for the next decrease. Time O((1+output rows) (P+Z) log(D+2)) for total pixels P, total rectangles Z and longest dimension D. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop This covers coordinate planning only. A future extension could handle acceleration bounds.

Append an optional list of hold flags, one boolean per transition. A true flag forces the crop origin to stay fixed even at high speed. A simultaneous cut and hold is invalid. Omission allows normal movement. A hold can make a path impossible. This planner returns coordinates only. A next extension could price movement within a shot.

After hold flags optionally append a twelfth field of [maximum x displacement, maximum y displacement] pairs, one per transition. Both values are nonnegative integers in pixels per transition, independent of tick spacing. Each hard limit applies even at cuts. Holds still force zero displacement. Omission leaves both axes unrestricted by this additional rule. Only coordinates are returned.

Append a thirteenth field after displacement limits with a positive integer weight for each frame. Default all ones. Multiply each hole count by its weight only in the summed objective. The second output column becomes the weighted total. Hard ceilings still constrain unweighted holes. This can trade more holes in low priority frames for fewer in a key frame. The output remains a coordinate plan.

Optionally append a fourteenth field of importance maps, one nonnegative integer grid matching each frame. Add the sum of importance outside each crop to the weighted holes. Minimize this combined penalty, reported in the second output column. Hole ceilings still count missing pixels only. Omitting maps gives zero outside penalty. Importance is supplied by the caller. A second summed-area table evaluates each rectangle in constant time. The output is a coordinate plan.

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`{"charge_rates": {"options": [{"routes": [1, null, null, 1, 1, null], "covered": [0, 3, 4], "peak": 0, "dropped": [0]}, {"routes": [null, 1, null, 1, null, null], "covered": [1, 3], "peak": 3, "dropped": []}, {"routes": [1, null, null, 1, 1, 1], "covered": [0, 3, 4, 5], "peak": 3, "dropped": [0]}, {"routes": [1, 1, null, 1, null, null], "covered": [0, 1, 3], "peak": 1, "dropped": [0, 1]}, {"routes": [1, 1, null, null, 1, null], "covered": [0, 1, 4], "peak": 0, "dropped": []}, {"routes": [1, null, 1, 1, 1, null], "covered": [0, 2, 3, 4], "peak": 3, "dropped": []}, {"routes": [null, null, 1, null, null, 1], "covered": [2, 5], "peak": 1, "dropped": []}], "bounds": {"0": [1, 3], "1": [3, 3], "2": [1, 4], "3": [1, 8], "4": [3, 8], "5": [1, 6]}, "mandatory": [], "cap": 3, "drops": 2, "groups": {"0": 2, "1": 1, "2": 2, "3": 3, "4": 3, "5": 0}, "fees": {"0": 3, "1": 2, "2": 2, "3": 3}, "limit": 11, "target": 1, "costs": {"0": 1, "1": 2, "2": 5, "3": 10}, "failures": 1, "domains": {"0": 0, "1": 0, "2": 1, "3": 1}, "extra": {"0": [99], "1": [99], "2": [99], "3": [99]}, "required": {"0": 1, "1": 1, "2": 1, "3": 1}, "units": {"0": [3, 1], "1": [3, 1], "2": [3, 1], "3": [3, 1]}, "demand": {"0": 2, "1": 2, "2": 2, "3": 2}, "ceilings": {"99": 3, "0": 3, "1": 3}, "allowance": 2, "rates": {"99": [1, 2], "0": [1, 2], "1": [1, 2]}, "budget": 5}}`

Expected JSON output is `{"status": "bounded", "maximum": 2, "plans": [{"withdraw": [0, 1, 3, 4], "options": [6], "through": null, "failure": {"spend": 0, "raised": [], "rival": [2, 3, 5], "regret": 5}, "minimal_breaches": [[]], "stabilizers": [], "minimum_effort": null, "optimal_sets": [], "unavoidable": [], "resilient_effort": null, "resilient_sets": [], "obstruction": {"breach": [], "lost": []}, "domain_effort": null, "domain_sets": [], "domain_obstruction": {"breach": [], "outages": []}, "cascade_effort": null, "cascade_sets": [], "cascade_obstruction": {"breach": [], "outages": [99]}, "fallback_effort": null, "fallback_sets": [], "fallback_obstruction": {"breach": [], "outages": [99]}, "throughput_effort": null, "throughput_sets": [], "throughput_obstruction": {"breach": [], "outages": [99]}, "offers": [], "funded_index": null, "headroom": null, "tradeoffs": [], "affordable_index": null}, {"withdraw": [0, 2, 4, 5], "options": [1], "through": null, "failure": {"spend": 0, "raised": [], "rival": [2, 3, 5], "regret": 3}, "minimal_breaches": [[]], "stabilizers": [], "minimum_effort": null, "optimal_sets": [], "unavoidable": [], "resilient_effort": null, "resilient_sets": [], "obstruction": {"breach": [], "lost": []}, "domain_effort": null, "domain_sets": [], "domain_obstruction": {"breach": [], "outages": []}, "cascade_effort": null, "cascade_sets": [], "cascade_obstruction": {"breach": [], "outages": [99]}, "fallback_effort": null, "fallback_sets": [], "fallback_obstruction": {"breach": [], "outages": [99]}, "throughput_effort": null, "throughput_sets": [], "throughput_obstruction": {"breach": [], "outages": [99]}, "offers": [], "funded_index": null, "headroom": null, "tradeoffs": [], "affordable_index": null}, {"withdraw": [1, 2], "options": [2], "through": 1, "failure": {"spend": 2, "raised": [2], "rival": [1, 5], "regret": 3}, "minimal_breaches": [[2]], "stabilizers": [[2]], "minimum_effort": 5, "optimal_sets": [[2]], "unavoidable": null, "resilient_effort": null, "resilient_sets": [], "obstruction": {"breach": [2], "lost": [2]}, "domain_effort": null, "domain_sets": [], "domain_obstruction": {"breach": [2], "outages": [1]}, "cascade_effort": null, "cascade_sets": [], "cascade_obstruction": {"breach": [2], "outages": [99]}, "fallback_effort": 5, "fallback_sets": [[2]], "fallback_obstruction": null, "throughput_effort": null, "throughput_sets": [], "throughput_obstruction": {"breach": [2], "outages": [1]}, "offers": [], "funded_index": null, "headroom": null, "tradeoffs": [], "affordable_index": null}, {"withdraw": [1, 2, 5], "options": [0], "through": null, "failure": {"spend": 0, "raised": [], "rival": [2, 3, 5], "regret": 2}, "minimal_breaches": [[]], "stabilizers": [], "minimum_effort": null, "optimal_sets": [], "unavoidable": [], "resilient_effort": null, "resilient_sets": [], "obstruction": {"breach": [], "lost": []}, "domain_effort": null, "domain_sets": [], "domain_obstruction": {"breach": [], "outages": []}, "cascade_effort": null, "cascade_sets": [], "cascade_obstruction": {"breach": [], "outages": [99]}, "fallback_effort": null, "fallback_sets": [], "fallback_obstruction": {"breach": [], "outages": [99]}, "throughput_effort": null, "throughput_sets": [], "throughput_obstruction": {"breach": [], "outages": [99]}, "offers": [], "funded_index": null, "headroom": null, "tradeoffs": [], "affordable_index": null}, {"withdraw": [1, 5], "options": [5], "through": 2, "failure": {"spend": 3, "raised": [0], "rival": [1, 2], "regret": 5}, "minimal_breaches": [[0]], "stabilizers": [[0]], "minimum_effort": 1, "optimal_sets": [[0]], "unavoidable": null, "resilient_effort": null, "resilient_sets": [], "obstruction": {"breach": [0], "lost": [0]}, "domain_effort": null, "domain_sets": [], "domain_obstruction": {"breach": [0], "outages": [0]}, "cascade_effort": null, "cascade_sets": [], "cascade_obstruction": {"breach": [0], "outages": [99]}, "fallback_effort": 1, "fallback_sets": [[0]], "fallback_obstruction": null, "throughput_effort": null, "throughput_sets": [], "throughput_obstruction": {"breach": [0], "outages": [0]}, "offers": [], "funded_index": null, "headroom": null, "tradeoffs": [], "affordable_index": null}, {"withdraw": [2, 3, 5], "options": [4], "through": 1, "failure": {"spend": 2, "raised": [2], "rival": [1, 5], "regret": 2}, "minimal_breaches": [[0], [2], [3]], "stabilizers": [[0, 2, 3]], "minimum_effort": 16, "optimal_sets": [[0, 2, 3]], "unavoidable": null, "resilient_effort": null, "resilient_sets": [], "obstruction": {"breach": [0], "lost": [0]}, "domain_effort": null, "domain_sets": [], "domain_obstruction": {"breach": [0], "outages": [0]}, "cascade_effort": null, "cascade_sets": [], "cascade_obstruction": {"breach": [0], "outages": [99]}, "fallback_effort": 16, "fallback_sets": [[0, 2, 3]], "fallback_obstruction": null, "throughput_effort": null, "throughput_sets": [], "throughput_obstruction": {"breach": [0], "outages": [0]}, "offers": [], "funded_index": null, "headroom": null, "tradeoffs": [], "affordable_index": null}, {"withdraw": [2, 4, 5], "options": [3], "through": null, "failure": {"spend": 0, "raised": [], "rival": [2, 3, 5], "regret": 2}, "minimal_breaches": [[]], "stabilizers": [], "minimum_effort": null, "optimal_sets": [], "unavoidable": [], "resilient_effort": null, "resilient_sets": [], "obstruction": {"breach": [], "lost": []}, "domain_effort": null, "domain_sets": [], "domain_obstruction": {"breach": [], "outages": []}, "cascade_effort": null, "cascade_sets": [], "cascade_obstruction": {"breach": [], "outages": [99]}, "fallback_effort": null, "fallback_sets": [], "fallback_obstruction": {"breach": [], "outages": [99]}, "throughput_effort": null, "throughput_sets": [], "throughput_obstruction": {"breach": [], "outages": [99]}, "offers": [], "funded_index": null, "headroom": null, "tradeoffs": [], "affordable_index": null}]}`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
