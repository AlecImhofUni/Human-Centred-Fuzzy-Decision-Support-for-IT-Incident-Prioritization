# Extracted from the supplied group notebook; inference definitions unchanged.
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
import matplotlib.pyplot as plt

# Define the input variables
impact = ctrl.Antecedent(np.arange(0, 10.1, 0.1), 'impact')
urgency = ctrl.Antecedent(np.arange(0, 10.1, 0.1), 'urgency')

# Define the output variable
priority = ctrl.Consequent(np.arange(0, 10.1, 0.1), 'priority')

# Impact membership functions
impact['low'] = fuzz.trimf(impact.universe, [0, 0, 5])
impact['medium'] = fuzz.trimf(impact.universe, [0, 5, 10])
impact['high'] = fuzz.trimf(impact.universe, [5, 10, 10])

# Urgency membership functions
urgency['low'] = fuzz.trimf(urgency.universe, [0, 0, 5])
urgency['medium'] = fuzz.trimf(urgency.universe, [0, 5, 10])
urgency['high'] = fuzz.trimf(urgency.universe, [5, 10, 10])

# Priority membership functions
priority['low'] = fuzz.trimf(priority.universe, [0, 0, 3.5])
priority['medium'] = fuzz.trimf(priority.universe, [2, 4, 6])
priority['high'] = fuzz.trimf(priority.universe, [4.5, 6.5, 8.5])
priority['critical'] = fuzz.trimf(priority.universe, [7, 10, 10])

# Rules for low impact
rule1 = ctrl.Rule(impact['low'] & urgency['low'], priority['low'])
rule2 = ctrl.Rule(impact['low'] & urgency['medium'], priority['medium'])
rule3 = ctrl.Rule(impact['low'] & urgency['high'], priority['high'])

# Rules for medium impact
rule4 = ctrl.Rule(impact['medium'] & urgency['low'], priority['medium'])
rule5 = ctrl.Rule(impact['medium'] & urgency['medium'], priority['medium'])
rule6 = ctrl.Rule(impact['medium'] & urgency['high'], priority['high'])

# Rules for high impact
rule7 = ctrl.Rule(impact['high'] & urgency['low'], priority['high'])
rule8 = ctrl.Rule(impact['high'] & urgency['medium'], priority['high'])
rule9 = ctrl.Rule(impact['high'] & urgency['high'], priority['critical'])

# Combine the fuzzy rules
incident_ctrl = ctrl.ControlSystem([
    rule1, rule2, rule3,
    rule4, rule5, rule6,
    rule7, rule8, rule9
])

# Create the simulation
incident_sim = ctrl.ControlSystemSimulation(incident_ctrl)

# Crisp rule: if the main service is blocked, the priority is automatically the highest (10 = Critical)
def main_service_gate(main_service_blocked):
    return 10 if main_service_blocked else None

# Inputs of the importance subsystem
severity = ctrl.Antecedent(np.arange(0, 10.1, 0.1), 'severity')
criticality = ctrl.Antecedent(np.arange(0, 10.1, 0.1), 'criticality')
affected_users_pct = ctrl.Antecedent(np.arange(0, 100.1, 0.5), 'affected_users_pct')

# Output of the importance subsystem (extended universe, see below)
importance_out = ctrl.Consequent(np.arange(-5, 15.1, 0.1), 'importance')

# Inputs and output of the priority subsystem
# (skfuzzy does not allow one variable to be both an output and an input,
# so importance is defined a second time as an input)
importance_in = ctrl.Antecedent(np.arange(0, 10.1, 0.1), 'importance')
ext_urgency = ctrl.Antecedent(np.arange(0, 10.1, 0.1), 'urgency')
ext_priority = ctrl.Consequent(np.arange(-3.5, 13.6, 0.1), 'priority')

# Severity and criticality membership functions
severity['negligible'] = fuzz.trimf(severity.universe, [0, 0, 5])
severity['moderate'] = fuzz.trimf(severity.universe, [0, 5, 10])
severity['severe'] = fuzz.trimf(severity.universe, [5, 10, 10])

criticality['low'] = fuzz.trimf(criticality.universe, [0, 0, 5])
criticality['medium'] = fuzz.trimf(criticality.universe, [0, 5, 10])
criticality['high'] = fuzz.trimf(criticality.universe, [5, 10, 10])

# Affected users: a few percent is already noticeable
affected_users_pct['few'] = fuzz.trapmf(affected_users_pct.universe, [0, 0, 2, 10])
affected_users_pct['some'] = fuzz.trimf(affected_users_pct.universe, [5, 20, 40])
affected_users_pct['many'] = fuzz.trapmf(affected_users_pct.universe, [30, 50, 100, 100])

# Importance output: outer sets centred on 0 and 10, universe extended to -5..15
importance_out['low'] = fuzz.trimf(importance_out.universe, [-5, 0, 5])
importance_out['medium'] = fuzz.trimf(importance_out.universe, [0, 5, 10])
importance_out['high'] = fuzz.trimf(importance_out.universe, [5, 10, 15])

# Importance and urgency as inputs of the priority subsystem (same sets as the baseline)
importance_in['low'] = fuzz.trimf(importance_in.universe, [0, 0, 5])
importance_in['medium'] = fuzz.trimf(importance_in.universe, [0, 5, 10])
importance_in['high'] = fuzz.trimf(importance_in.universe, [5, 10, 10])

ext_urgency['low'] = fuzz.trimf(ext_urgency.universe, [0, 0, 5])
ext_urgency['medium'] = fuzz.trimf(ext_urgency.universe, [0, 5, 10])
ext_urgency['high'] = fuzz.trimf(ext_urgency.universe, [5, 10, 10])

# Priority output: same middle sets as the baseline, outer sets centred on 0 and 10
ext_priority['low'] = fuzz.trimf(ext_priority.universe, [-3.5, 0, 3.5])
ext_priority['medium'] = fuzz.trimf(ext_priority.universe, [2, 4, 6])
ext_priority['high'] = fuzz.trimf(ext_priority.universe, [4.5, 6.5, 8.5])
ext_priority['critical'] = fuzz.trimf(ext_priority.universe, [7, 10, 13])

# Rule 1 is handled by main_service_gate()

# Importance rules
imp_rule1 = ctrl.Rule(severity['negligible'] | (criticality['low'] & affected_users_pct['few']), importance_out['low'])
imp_rule2 = ctrl.Rule(severity['moderate'] | (severity['severe'] & criticality['low']), importance_out['medium'])
imp_rule3 = ctrl.Rule((severity['severe'] & (criticality['medium'] | criticality['high'])) | (criticality['high'] & affected_users_pct['many']), importance_out['high'])

# Priority rules: the baseline's 9-rule matrix with importance instead of impact
ext_rule1 = ctrl.Rule(importance_in['low'] & ext_urgency['low'], ext_priority['low'])
ext_rule2 = ctrl.Rule(importance_in['low'] & ext_urgency['medium'], ext_priority['medium'])
ext_rule3 = ctrl.Rule(importance_in['low'] & ext_urgency['high'], ext_priority['high'])
ext_rule4 = ctrl.Rule(importance_in['medium'] & ext_urgency['low'], ext_priority['medium'])
ext_rule5 = ctrl.Rule(importance_in['medium'] & ext_urgency['medium'], ext_priority['medium'])
ext_rule6 = ctrl.Rule(importance_in['medium'] & ext_urgency['high'], ext_priority['high'])
ext_rule7 = ctrl.Rule(importance_in['high'] & ext_urgency['low'], ext_priority['high'])
ext_rule8 = ctrl.Rule(importance_in['high'] & ext_urgency['medium'], ext_priority['high'])
ext_rule9 = ctrl.Rule(importance_in['high'] & ext_urgency['high'], ext_priority['critical'])

# Control systems
importance_ctrl = ctrl.ControlSystem([imp_rule1, imp_rule2, imp_rule3])
ext_priority_ctrl = ctrl.ControlSystem([ext_rule1, ext_rule2, ext_rule3,
                                        ext_rule4, ext_rule5, ext_rule6,
                                        ext_rule7, ext_rule8, ext_rule9])

def compute_priority_extended(main_service_blocked, severity_value, criticality_value, users_pct, urgency_value,
                              importance_system=importance_ctrl):
    # Crisp rule: main service blocked -> Critical, fuzzy system skipped
    gate = main_service_gate(main_service_blocked)
    if gate is not None:
        return None, gate, None

    # Importance subsystem
    importance_sim = ctrl.ControlSystemSimulation(importance_system)
    importance_sim.input['severity'] = severity_value
    importance_sim.input['criticality'] = criticality_value
    importance_sim.input['affected_users_pct'] = users_pct
    importance_sim.compute()
    importance_value = float(np.clip(importance_sim.output['importance'], 0, 10))

    # Priority subsystem
    priority_sim = ctrl.ControlSystemSimulation(ext_priority_ctrl)
    priority_sim.input['importance'] = importance_value
    priority_sim.input['urgency'] = urgency_value
    priority_sim.compute()
    priority_value = float(np.clip(priority_sim.output['priority'], 0, 10))

    return importance_value, priority_value, priority_sim

def get_priority_label(score):
    if score < 3:
        return "Low"
    elif score < 5:
        return "Medium"
    elif score < 7:
        return "High"
    else:
        return "Critical"

eval_cases = [
    # Sampson's scenarios from Part 1
    ('S1: Departmental network disruption', 7,  False,  7,  7,  75,   8, 'High'),
    ('S2: Printer malfunction (1 user)',    2,  False,  2,  2,   7,   2, 'Low'),
    ('S3: ERP system outage',               9,  True,  10, 10,  80,   9, 'Critical'),
    ('S4: Reporting app down, not urgent',  8,  False,  4,  5,  30,   2, 'Medium'),
    ('S5: Regulatory portal, 1 user',       2,  False, 10,  8,   1,   9, 'High'),
    # Additional typical incidents
    ('Login down for all users',           10,  True,  10, 10, 100,  10, 'Critical'),
    ('Payment checkout down',               9,  True,  10, 10,  90,   9, 'Critical'),
    ('Suspected security breach in auth',   6,  False,  3, 10,  10,  10, 'Critical'),
    ('Disk almost full, no user impact yet',2,  False,  1,  9,   0,   9, 'High'),
    ('Memory leak in API, errors growing',  6,  False,  5,  9,  30,   8, 'High'),
    ('File upload fails for half of users', 7,  False,  9,  7,  50,   6, 'High'),
    ('Slow search for most users',          5,  False,  5,  6,  80,   4, 'Medium'),
    ('Email notifications delayed',         4,  False,  4,  5,  40,   5, 'Medium'),
    ('App crash on one phone model',        4,  False,  9,  7,   3,   3, 'Medium'),
    ('Internal wiki down',                  4,  False, 10,  2, 100,   1, 'Low'),
    ('Report export fails for one team',    3,  False,  9,  3,   5,   2, 'Low'),
    ('One user cannot reset password',      2,  False,  9,  8, 0.1,   1, 'Low'),
    ('Typo on the settings page',           1,  False,  1,  2, 100,   0, 'Low'),
    ('Outdated help text',                  1,  False,  0,  1, 100,   0, 'Low'),
    ('Extreme: all inputs maximal',        10,  False, 10, 10, 100,  10, 'Critical'),
    ('Extreme: all inputs minimal',         0,  False,  0,  0,   0,   0, 'Low'),
]

def compute_priority_baseline(impact_value, urgency_value):
    simulation = ctrl.ControlSystemSimulation(incident_ctrl)
    simulation.input['impact'] = impact_value
    simulation.input['urgency'] = urgency_value
    simulation.compute()
    return simulation.output['priority']

imp_rule1_v3 = ctrl.Rule(severity['negligible'] | (criticality['low'] & affected_users_pct['few']), importance_out['low'])

imp_rule2_v3 = ctrl.Rule(severity['moderate'] | (severity['severe'] & criticality['low']) | (severity['severe'] & affected_users_pct['few']),
                         importance_out['medium'])

imp_rule3_v3 = ctrl.Rule((severity['severe'] & (criticality['medium'] | criticality['high']) & (affected_users_pct['some'] | affected_users_pct['many']))
                         | (criticality['high'] & affected_users_pct['many'] & ~severity['negligible']),
                         importance_out['high'])

imp_rule4_v3 = ctrl.Rule(criticality['high'], importance_out['medium'])

importance_ctrl_v3 = ctrl.ControlSystem([imp_rule1_v3, imp_rule2_v3, imp_rule3_v3, imp_rule4_v3])

def compute_priority_v3(main_service_blocked, severity_value, criticality_value, users_pct, urgency_value):
    # Crisp rule: main service blocked -> Critical, fuzzy system skipped
    gate = main_service_gate(main_service_blocked)
    if gate is not None:
        return None, gate, None

    # Importance subsystem (version 3 rules)
    importance_sim = ctrl.ControlSystemSimulation(importance_ctrl_v3)
    importance_sim.input['severity'] = severity_value
    importance_sim.input['criticality'] = criticality_value
    importance_sim.input['affected_users_pct'] = users_pct
    importance_sim.compute()
    importance_value = float(np.clip(importance_sim.output['importance'], 0, 10))

    # Sampson's original priority system, with importance in place of impact
    simulation = ctrl.ControlSystemSimulation(incident_ctrl)
    simulation.input['impact'] = importance_value
    simulation.input['urgency'] = urgency_value
    simulation.compute()

    return importance_value, simulation.output['priority'], simulation

dataset_extended_inputs = {
    'INC-001': (True,  10, 10, 100, 'Production ERP down at all plants, no workaround'),
    'INC-002': (True,   9, 10,  80, 'Store payments fail at all 45 stores, cash only in some'),
    'INC-003': (True,  10, 10,  15, 'Patient records (main clinical system) unavailable in two wards'),
    'INC-004': (False,  8, 10,  70, 'SSO: new logins blocked for 1,200 staff, existing sessions work'),
    'INC-005': (False, 10,  8, 100, 'Payroll export impossible, no tested alternative'),
    'INC-006': (False,  7,  7,  20, 'Regional office repeatedly loses central apps, hotspots for few'),
    'INC-007': (False,  5,  7,  30, 'Scanners down in one warehouse, manual recording at half speed'),
    'INC-008': (False,  8,  9,  10, 'Security analysts get no alerts for a critical server group'),
    'INC-009': (False,  4,  4,  10, 'Shared drive slow for 35 employees, files still accessible'),
    'INC-010': (False,  2,  3,   2, 'One room video unit down, staff can join from laptops'),
    'INC-011': (False,  3,  5, 100, 'Notifications 40 min late for all agents, manual refresh works'),
    'INC-012': (False,  2,  2,   5, 'Printer for 25 employees offline, second printer available'),
    'INC-013': (False,  1,  2,  30, 'Cosmetic banner issue, content usable'),
    'INC-014': (False,  0,  1, 0.1, 'Optional software request, nothing is broken'),
    'INC-015': (False,  1,  1, 0.1, 'One mouse, spare available'),
    'INC-016': (False,  2,  2,   1, 'Archive 15 s slower for fewer than five users'),
    'INC-017': (False,  3,  6, 0.1, 'One laptop fails, loaner and synced files available'),
    'INC-018': (False,  1,  4,  90, 'Wrong calendar colours for 900 users, functions work'),
    'INC-019': (False,  2,  9,   5, 'Backups failing, database works, recovery exposure growing'),
    'INC-020': (False,  4,  7,  15, 'Customer portal slow for 15 % of sessions, transactions complete'),
}
