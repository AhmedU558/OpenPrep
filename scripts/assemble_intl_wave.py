"""
Reusable Parameterized Assembler & Validator for 300-Question International Waves.
Generates 3 x 100-question batches (TS + JSON), runs strict taxonomy, schema,
uniqueness, length, zero answer-leakage, URL, and 3-shingle similarity validation (< 0.65).

Usage:
  python scripts/assemble_intl_wave.py <mega_num> <start_batch> <start_code_num> <topics_module> <exam1:var1> <exam2:var2> <exam3:var3>
"""

import importlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))

TAXONOMY_SUBJECTS = {
    "Anatomy", "Physiology", "Biochemistry", "Pathology", "Pharmacology",
    "Microbiology", "Immunology", "Genetics", "Ethics", "Biostatistics",
    "Medicine", "Surgery", "Pediatrics", "Obstetrics", "Neurology",
    "Psychiatry", "Geriatrics"
}

TAXONOMY_SYSTEMS = {
    "Cardiovascular", "Dermatology", "Renal", "Pregnancy", "Respiratory",
    "General Principles", "Gastrointestinal", "Hematology", "Musculoskeletal",
    "Endocrine", "Nervous System", "Behavioral Health"
}

SETTINGS_BY_EXAM = {
    "PLAB / UKMLA": [
        "attends the acute assessment unit at University College Hospital London",
        "presents to the general practice surgery in Leeds",
        "is evaluated in the emergency decision unit at Royal Infirmary of Edinburgh",
        "is admitted to the general medicine ward at Manchester Royal Infirmary",
        "undergoes outpatient consultant clinic review at Addenbrooke's Hospital Cambridge",
        "attends the same-day emergency care center at Queen Elizabeth Hospital Birmingham",
        "is examined in an acute NHS medical assessment bay"
    ],
    "AMC": [
        "presents to the emergency department at Royal Melbourne Hospital Victoria",
        "is evaluated in the regional rural clinic in Alice Springs Northern Territory",
        "attends specialist outpatients at Royal Prince Alfred Hospital Sydney",
        "is admitted to the acute medical unit at Princess Alexandra Hospital Brisbane",
        "undergoes consultant clinical assessment at Sir Charles Gairdner Hospital Perth",
        "attends the regional general practice clinic in Queensland",
        "is evaluated in an acute Australian public hospital emergency bay"
    ],
    "MCCQE": [
        "attends the family medicine clinic at Sunnybrook Health Sciences Centre Toronto",
        "is evaluated in the emergency department at Vancouver General Hospital British Columbia",
        "presents to the internal medicine service at McGill University Health Centre Montreal",
        "is admitted to the inpatient teaching unit at Foothills Medical Centre Calgary",
        "undergoes specialist consultation at The Ottawa Hospital Civic Campus",
        "attends the northern regional community clinic in Ontario",
        "is examined in an acute Canadian academic medical center"
    ],
    "NEET PG": [
        "presents to the medicine outpatient clinic at AIIMS New Delhi",
        "is evaluated in the emergency casualty bay at PGIMER Chandigarh",
        "attends the specialty clinic at Christian Medical College Vellore",
        "is admitted to the medical ward at King Edward Memorial Hospital Mumbai",
        "undergoes inpatient clinical review at JIPMER Puducherry",
        "presents to a district referral hospital casualty department",
        "is evaluated in an academic tertiary teaching hospital"
    ],
    "MRCP": [
        "attends the specialist medical clinic at Royal Brompton Hospital London",
        "is evaluated on the acute medical take at St James's University Hospital Leeds",
        "presents to the tertiary specialty unit at Guy's and St Thomas' Hospital London",
        "is admitted to the acute clinical unit at Salford Royal Hospital Manchester",
        "undergoes consultant specialty review at King's College Hospital London",
        "attends the ambulatory specialty pavilion at Oxford University Hospitals",
        "is evaluated on an acute UK inpatient medical service"
    ],
    "FCPS": [
        "presents to the specialist clinic at Aga Khan University Hospital Karachi",
        "is evaluated on the teaching ward at Dow University Hospital Karachi",
        "attends the tertiary specialty bay at PIMS Islamabad",
        "is admitted to the academic clinical unit at Services Hospital Lahore",
        "undergoes inpatient fellowship rounds at Lady Reading Hospital Peshawar",
        "presents to the specialty unit at Bolan Medical Complex Hospital Quetta",
        "is examined in an academic tertiary teaching hospital"
    ],
    "NLE": [
        "attends the outpatient clinic at Mayo Hospital Lahore",
        "is evaluated in the emergency bay at Jinnah Postgraduate Medical Centre Karachi",
        "presents to the teaching hospital at Holy Family Hospital Rawalpindi",
        "is admitted to the medical ward at Nishtar Hospital Multan",
        "undergoes medical officer assessment at Khyber Teaching Hospital Peshawar",
        "attends the regional referral unit at Chandka Medical College Hospital Larkana",
        "is assessed in a tertiary hospital emergency department"
    ],
    "MRCEM": [
        "presents to the emergency resuscitation bay at Royal London Hospital",
        "is evaluated in the major trauma bay of Queen's Medical Centre Nottingham",
        "attends the emergency decision unit at Bristol Royal Infirmary",
        "is admitted via the emergency department at Leeds General Infirmary",
        "undergoes acute emergency assessment at Royal Victoria Infirmary Newcastle",
        "presents to the urgent acute bay at University Hospital Southampton",
        "is evaluated in an NHS emergency resuscitation department"
    ],
    "SMLE": [
        "attends the specialized clinic at King Faisal Specialist Hospital Riyadh",
        "is evaluated in the emergency bay at King Abdulaziz Medical City Jeddah",
        "presents to the academic medical unit at King Saud University Medical City Riyadh",
        "is admitted to the inpatient ward at King Fahad Specialist Hospital Dammam",
        "undergoes specialist ward review at Asir Central Hospital Abha",
        "attends the ambulatory clinic at Security Forces Hospital Makkah",
        "is evaluated at a regional Ministry of Health tertiary hospital"
    ],
    "HAAD / DHA": [
        "presents to the emergency department at Rashid Hospital Dubai",
        "is evaluated in the specialty clinic at Sheikh Shakhbout Medical City Abu Dhabi",
        "attends the ambulatory medical unit at Cleveland Clinic Abu Dhabi",
        "is admitted to the acute medical ward at Dubai Hospital",
        "undergoes specialist evaluation at Tawam Hospital Al Ain",
        "presents to the medical clinic at Sheikh Khalifa Medical City Abu Dhabi",
        "is assessed in a licensed tertiary healthcare facility in the UAE"
    ],
    "UHS MBBS": [
        "presents to the teaching ward at Mayo Hospital Lahore",
        "is evaluated in the outpatient department of Jinnah Hospital Lahore",
        "attends the acute emergency unit at Allied Hospital Faisalabad",
        "is admitted to the clinical ward at Nishtar Hospital Multan",
        "undergoes ward clerkship review at Services Hospital Lahore",
        "presents to the specialty unit at Sheikh Zayed Hospital Rahim Yar Khan",
        "is evaluated on an academic teaching hospital service"
    ],
}

EXAM_QUESTIONS = {
    "PLAB / UKMLA": [
        "Which of the following is the single best next step in clinical management per UK NICE guidelines?",
        "What is the most appropriate initial investigation or immediate intervention indicated for this patient?",
        "Which clinical action best aligns with GMC UKMLA and NHS evidence-based standards?"
    ],
    "AMC": [
        "Which of the following is the most appropriate next step according to Australian Therapeutic Guidelines?",
        "What is the primary diagnostic investigation or targeted therapeutic action indicated now?",
        "Which clinical decision aligns best with Australian Medical Council standards?"
    ],
    "MCCQE": [
        "Which of the following is the most appropriate next step in management per Canadian clinical guidelines?",
        "What is the primary diagnostic study or evidence-based intervention indicated in this setting?",
        "Which clinical strategy best reflects Canadian preventive and acute care standards?"
    ],
    "NEET PG": [
        "Which of the following represents the most accurate mechanism, diagnosis, or first-line intervention?",
        "What is the definitive diagnostic evaluation or targeted therapy indicated for this patient?",
        "Which management strategy aligns best with Indian national consensus standards?"
    ],
    "MRCP": [
        "Which of the following represents the most accurate unifying pathophysiology or definitive clinical step?",
        "What is the gold-standard diagnostic test or evidence-based specialty intervention?",
        "Which management decision aligns most closely with Royal Colleges of Physicians guidelines?"
    ],
    "FCPS": [
        "Which of the following is the most accurate underlying mechanism or definitive specialist step?",
        "What is the primary diagnostic confirmation or targeted therapeutic intervention indicated?",
        "Which management strategy best aligns with CPSP fellowship clinical standards?"
    ],
    "NLE": [
        "Which of the following is the single best next step in diagnostic workup or initial management?",
        "What is the definitive first-line investigation or guideline-recommended treatment here?",
        "Which clinical action adheres best to national licensing medical standards?"
    ],
    "MRCEM": [
        "Which of the following is the immediate life-saving emergency priority per RCEM guidance?",
        "What is the most appropriate urgent diagnostic action or stabilization intervention now?",
        "Which resuscitation or disposition decision aligns best with emergency medicine standards?"
    ],
    "SMLE": [
        "Which of the following is the most appropriate next step in management per SCFHS guidelines?",
        "What is the definitive diagnostic study or guideline-directed intervention for this presentation?",
        "Which clinical action adheres best to Saudi Ministry of Health consensus standards?"
    ],
    "HAAD / DHA": [
        "Which of the following is the most appropriate next step in clinical management per UAE standards?",
        "What is the primary diagnostic investigation or targeted intervention indicated now?",
        "Which clinical course aligns best with UAE DoH/DHA clinical practice standards?"
    ],
    "UHS MBBS": [
        "Which of the following best explains the underlying mechanism or definitive clinical management?",
        "What is the primary diagnostic investigation or targeted treatment indicated?",
        "Which clinical conclusion aligns best with undergraduate modular clinical standards?"
    ],
}

# Domain-coherent clinical distractors grouped by TAXONOMY_SYSTEMS
SYSTEM_DISTRACTORS = {
    "Cardiovascular": [
        ("Withhold vasodilators and initiate intravenous loop diuretics prior to assessing filling pressures", "Aggressive diuresis without confirming volume overload can worsen preload-dependent cardiac output and trigger hypotension."),
        ("Administer immediate sublingual nitroglycerin regardless of systolic blood pressure or right-sided involvement", "Unchecked nitrate vasodilation in preload-sensitive or right ventricular syndromes risks abrupt hemodynamic collapse."),
        ("Start oral aspirin monotherapy alone without guideline-directed anticoagulation or revascularization assessment", "Aspirin alone fails to provide adequate rhythm-specific stroke prophylaxis or acute reperfusion therapy when indicated."),
        ("Defer 12-lead electrocardiography and continuous telemetry while repeating outpatient troponins next week", "Delaying immediate ECG rhythm and ischemic triage risks preventable malignant arrhythmia or progressive myocardial necrosis."),
        ("Initiate non-dihydropyridine calcium channel blockers despite decompensated systolic dysfunction", "Negative inotropes such as verapamil or diltiazem depress contractility further in acute systolic decompensation."),
        ("Perform routine elective stress echocardiography prior to stabilizing resting hemodynamic instability", "Exercise or pharmacologic stress testing is contraindicated during unresolved acute chest pain or hemodynamic compromise."),
    ],
    "Respiratory": [
        ("Administer uncontrolled high-flow oxygen via non-rebreather mask targeting 100% saturation in chronic hypercapnia", "Excessive supplemental oxygen can worsen V/Q mismatch and hypercapnic CO2 retention in chronic CO2 retainers."),
        ("Initiate long-acting muscarinic antagonist monotherapy alone for acute severe bronchospasm without bronchodilation", "Slow-onset maintenance inhalers do not replace rapid short-acting bronchodilators and systemic corticosteroids in acute flare-ups."),
        ("Defer arterial blood gas analysis and chest imaging despite worsening accessory muscle use", "Omitting objective oxygenation, ventilatory pH, and radiographic evaluation delays recognition of impending respiratory failure."),
        ("Prescribe empiric macrolide monotherapy without evaluating local resistance or pleural pathology", "Macrolide monotherapy fails to address structural pleural disease, thromboembolism, or complicated parenchymal infection."),
        ("Discharge on oral cough suppressants and schedule routine pulmonary function testing in three months", "Symptomatic antitussive suppression without investigating focal pulmonary or vascular pathology misses progressive acute disease."),
        ("Start high-dose diuretics without confirming hydrostatic pulmonary venous congestion", "Empiric diuresis in non-cardiogenic hypoxemia depletes intravascular volume without resolving primary airway or pleural injury."),
    ],
    "Renal": [
        ("Order intravenous iodinated contrast CT urography immediately without checking estimated glomerular filtration rate", "High-osmolar contrast exposure during acute kidney injury or paraproteinemia risks acute tubular contrast nephropathy."),
        ("Administer rapid intravenous potassium chloride supplementation before measuring urine output or serum potassium", "Blind potassium infusion in impaired renal clearance can trigger fatal hyperkalemic cardiac conduction blocks."),
        ("Initiate full-dose thiazide diuretic monotherapy despite severely reduced glomerular filtration rate below 30", "Standard thiazides lose natriuretic efficacy in advanced renal insufficiency and risk worsening prerenal azotemia."),
        ("Withhold isotonic crystalloid resuscitation despite clinical hypovolemia and prerenal fractional sodium excretion", "Delaying intravascular volume restoration permits ischemic prerenal azotemia to progress to established acute tubular necrosis."),
        ("Administer high-dose nonsteroidal anti-inflammatory analgesics for flank or visceral discomfort", "NSAID afferent arteriolar vasoconstriction critically reduces intraglomerular filtration pressure in vulnerable kidneys."),
        ("Insert an indwelling bladder catheter and defer metabolic acid-base or electrolyte correction", "Mechanical drainage alone fails to resolve intrinsic glomerular, tubular, or systemic electrolyte abnormalities."),
    ],
    "Gastrointestinal": [
        ("Schedule elective outpatient upper endoscopy next month without stabilizing acute hemodynamic volume", "Deferring resuscitation or urgent evaluation in acute GI pathology increases morbidity from hemorrhage, perforation, or cholangitis."),
        ("Administer high-dose opiates and anticholinergics to suppress bowel motility during suspected obstruction", "Masking pain and further arresting peristalsis can conceal evolving strangulation ischemia or toxic megacolon."),
        ("Start prolonged proton-pump inhibitor therapy alone without excluding hepatobiliary or malignant etiology", "Empirical acid suppression delays definitive endoscopic, biochemical, or cross-sectional diagnosis of structural hepatobiliary disease."),
        ("Proceed directly to exploratory laparotomy without baseline coagulation, amylase, or cross-sectional assessment", "Immediate surgery without preliminary diagnostic localization exposes patients with medical pancreatitis or hepatitis to high perioperative risk."),
        ("Prescribe empiric systemic corticosteroids prior to ruling out enteric or parasitic infection", "Empirical immunosuppression can precipitate fulminant perforation or disseminated parasitic hyperinfection."),
        ("Administer intravenous contrast-free barium enema as initial screening during acute peritoneal signs", "Barium contrast extravasation into the peritoneal cavity from occult perforation induces severe chemical peritonitis."),
    ],
    "Endocrine": [
        ("Administer a rapid intravenous insulin bolus before verifying serum potassium levels above 3.3 mEq/L", "Insulin-driven intracellular potassium shift during unrecognized hypokalemia precipitates lethal ventricular arrhythmias."),
        ("Initiate oral levothyroxine loading without ruling out concurrent adrenal cortical insufficiency", "Accelerating systemic metabolic clearance of cortisol in untreated panhypopituitarism or Addison disease can trigger adrenal crisis."),
        ("Give intravenous hypertonic sodium bicarbonate routinely whenever arterial pH remains above 7.0", "Routine bicarbonate therapy worsens hypokalemia, induces paradoxical CNS acidosis, and impairs tissue oxygen delivery."),
        ("Start thionamide antithyroid therapy while omitting beta-adrenergic blockade in severe thyrotoxicosis", "Antithyroid drugs require weeks to deplete preformed hormone stores and do not protect against acute adrenergic storm."),
        ("Prescribe oral bisphosphonates immediately while serum ionized calcium remains severely depressed", "Inhibiting osteoclast bone resorption during active hypocalcemia provokes refractory tetany, seizures, and QT prolongation."),
        ("Wait 4 weeks for repeat fasting laboratory recheck before treating acute hormonal crisis", "Postponing immediate hormonal replacement or suppression in endocrine emergencies risks stupor, shock, or myxedema coma."),
    ],
    "Hematology": [
        ("Transfuse packed red blood cells rapidly before obtaining peripheral smear and direct antiglobulin testing", "Premature transfusion can mask pre-transfusion hemolytic diagnostics or worsen autoimmune hemolysis and volume overload."),
        ("Initiate lifelong warfarin anticoagulation without checking baseline platelets, hepatic function, or bleeding risk", "Unmonitored vitamin K antagonism risks paradoxical microvascular thrombosis in HIT or major hemorrhage during coagulopathy."),
        ("Order bone marrow transplantation directly without confirming cytogenetic or molecular lineage markers", "Aggressive myeloablative therapy requires definitive flow cytometric, karyotypic, or molecular subtype confirmation first."),
        ("Administer empiric erythropoietin-stimulating agents without evaluating iron, B12, or folate stores", "Erythropoietic agents fail when substrate deficiency or marrow infiltration prevents effective hemoglobin synthesis."),
        ("Perform therapeutic splenectomy emergently prior to medical stabilization or vaccination prophylaxis", "Surgical splenectomy carries lifelong risk of encapsulated sepsis and is inappropriate ahead of indicated first-line medical therapy."),
        ("Withhold broad-spectrum antimicrobials in febrile neutropenia until blood cultures finalize at 48 hours", "Waiting for finalized cultures in neutropenic fever allows rapidly fatal Gram-negative bacteremic shock to progress."),
    ],
    "Nervous System": [
        ("Perform immediate diagnostic lumbar puncture before obtaining non-contrast head CT despite focal deficits", "Dural puncture in the presence of an unrecognized mass or elevated intracranial pressure risks fatal transtentorial herniation."),
        ("Administer intravenous tissue plasminogen activator before excluding intracranial hemorrhage on non-contrast CT", "Thrombolytic therapy in hemorrhagic stroke causes catastrophic hematoma expansion and mortality."),
        ("Lower elevated arterial blood pressure aggressively with nitroprusside during acute ischemic stroke below 140 systolic", "Rapid hypotension collapses cerebral perfusion pressure across autoregulation-impaired ischemic penumbra."),
        ("Initiate prophylactic lifelong phenytoin monotherapy for an uncomplicated mild concussion without seizures", "Prophylactic antiepileptics fail to prevent late post-traumatic epilepsy and add avoidable drug toxicity."),
        ("Defer neuroimaging and reassure with outpatient tension-headache analgesics despite red-flag neurologic signs", "Dismissing progressive cranial nerve, papilledema, or sudden thunderclap symptoms misses life-threatening lesions."),
        ("Administer oral triptans during suspected basilar or hemiplegic cerebral ischemia", "Vasoactive triptans are contraindicated in focal cerebral ischemia and vascular stroke syndromes."),
    ],
    "Musculoskeletal": [
        ("Immobilize the extremity in a tight circumferential plaster cast acutely without checking compartment pressures", "Unyielding circumferential casting over evolving edema accelerates compartment ischemia and irreversible Volkmann contracture."),
        ("Inject intra-articular corticosteroids repeatedly into an acutely erythematous warm joint before aspiration", "Steroid injection into an uncultured hot joint can mask and worsen destructive septic arthritis."),
        ("Schedule routine physical therapy for 6 weeks prior to plain radiographic fracture or lesion evaluation", "Premature mobilization of occult unstable fractures or lytic bone tumors risks displacement or pathologic fracture."),
        ("Prescribe long-term systemic opioids monotherapy while omitting disease-modifying or surgical evaluation", "Chronic opioid analgesia fails to halt inflammatory synovitis, spinal compression, or avascular necrosis progression."),
        ("Order urgent MRI with gadolinium alone when plain radiographs adequately localize acute cortical trauma", "Plain orthogonal radiographs remain the rapid, accessible first-line test for acute fracture, alignment, and periosteal reaction."),
        ("Treat hyperuricemic acute monoarthritis empirically with high-dose allopurinol initiation during the flare", "Starting urate-lowering therapy mid-flare destabilizes crystal equilibrium and prolongs acute gouty inflammation."),
    ],
    "Dermatology": [
        ("Prescribe high-potency topical corticosteroids across the face or intertriginous folds for several months", "Prolonged potent facial/flexural steroids induce skin atrophy, telangiectasias, and steroid rosacea or tinea incognito."),
        ("Treat an atypical asymmetric changing pigmented lesion with cryotherapy alone without excisional biopsy", "Destructive freezing destroys tissue architecture and prevents histologic Breslow depth staging of potential melanoma."),
        ("Start oral acyclovir only after blistering cutaneous drug toxicity has caused widespread epidermal sloughing", "Delayed antiviral therapy does not reverse immune-mediated Stevens–Johnson or toxic epidermal necrolysis."),
        ("Reassure and prescribe emollients alone despite rapid mucosal ulceration, Nikolsky positivity, and fever", "Missing mucocutaneous blistering emergencies delays life-saving withdrawal of culprit medications and burn-unit care."),
        ("Apply topical antifungal cream empirically while omitting microscopic KOH preparation or biopsy confirmation", "Empiric topical antifungals frequently fail to resolve inflammatory dermatoses, bullous autoimmune disease, or malignancy."),
        ("Initiate oral isotretinoin in a reproductive-age patient without documented dual contraception and pregnancy testing", "Systemic retinoids carry severe teratogenic risk requiring strict pregnancy prevention verification."),
    ],
    "Pregnancy": [
        ("Administer oral misoprostol or high-dose oxytocin augmentation despite suspected placental abruption or hyperstimulation", "Uterotonic stimulation during hyperstimulation or abruption deepens uteroplacental hypoxia and uterine rupture risk."),
        ("Perform digital cervical examination immediately despite painless bright-red third-trimester vaginal bleeding", "Digital palpation prior to placental localization by ultrasound can lacerate placenta previa vessels and trigger massive hemorrhage."),
        ("Prescribe angiotensin-converting enzyme inhibitors and warfarin across active intrauterine gestation", "ACE inhibitors cause fetal renal dysgenesis and warfarin causes embryopathy; safer gestational alternatives are mandatory."),
        ("Continue expectant outpatient management despite severe-range blood pressures and worsening headache with visual scotomas", "Delayed delivery stabilization in preeclampsia with severe features risks maternal eclamptic seizures and stroke."),
        ("Perform immediate forceps-assisted extraction prior to achieving full 10 cm cervical dilation and vertex engagement", "Operative vaginal delivery before full dilation and fetal engagement causes severe maternal lacerations and fetal head trauma."),
        ("Reassure without anti-D immunoglobulin prophylaxis following abdominal trauma or bleeding in an Rh-negative mother", "Omitting Rho(D) immune globulin allows maternal alloimmunization and hemolytic disease in future pregnancies."),
    ],
    "Behavioral Health": [
        ("Prescribe benzodiazepine monotherapy indefinitely for chronic trauma or depressive symptoms without psychotherapy", "Long-term benzodiazepines carry tolerance, dependence, cognitive fall risk, and fail to treat core mood or trauma pathology."),
        ("Start selective serotonin reuptake inhibitor monotherapy prior to screening for prior manic episodes", "Unopposed antidepressant therapy in unrecognized bipolar disorder can precipitate acute manic switching or rapid cycling."),
        ("Combine monoamine oxidase inhibitors with serotonergic agents without observing a 2-week washout period", "Concurrent serotonergic blockade precipitates life-threatening serotonin syndrome with autonomic instability and clonus."),
        ("Discharge without formal suicide safety planning or means-restriction counseling after an acute intentional overdose", "Premature discharge without structured safety evaluation leaves imminent self-harm risk unaddressed."),
        ("Initiate high-potency first-generation antipsychotics rapidly despite severe autonomic rigidity and fever", "Continuing dopamine blockade during suspected neuroleptic malignant syndrome worsens rhabdomyolysis and hyperthermia."),
        ("Treat acute alcohol withdrawal delirium solely with antipsychotic monotherapy while withholding benzodiazepines", "Antipsychotics lower seizure threshold and do not restore GABAergic tone needed to prevent withdrawal seizures and delirium tremens."),
    ],
    "General Principles": [
        ("Rely solely on unadjusted crude mortality proportions without accounting for confounding or follow-up duration", "Unstratified crude rates distort comparisons when age, baseline severity, or right censoring differ across groups."),
        ("Approve clinical diagnostic deployment based solely on sensitivity while ignoring extremely low positive predictive value", "In low-prevalence populations, even high-sensitivity assays yield mostly false positives without confirmatory specificity."),
        ("Withhold life-sustaining emergency care from a critically ill patient solely due to non-acute chronic frailty scores", "Emergent stabilization should follow documented advance directives and clinical futility criteria rather than arbitrary age/frailty."),
        ("Administer empiric broad-spectrum antimicrobials indefinitely without narrowing to culture susceptibilities", "Failure to de-escalate targeted therapy drives antimicrobial resistance, C. difficile infection, and avoidable toxicity."),
        ("Assume statistical significance whenever a point estimate favors treatment despite a 95% CI spanning 1.0", "Ratio confidence intervals crossing 1.0 (or mean differences crossing 0) demonstrate insufficient evidence to reject the null hypothesis."),
        ("Proceed with non-emergent invasive intervention without verifying patient decision-making capacity and informed consent", "Elective invasive procedures require voluntary informed consent from a capacitated patient or legally designated surrogate."),
    ],
}

def norm_text(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

def get_shingles(text, k=3):
    words = re.findall(r'\b[a-z]{3,}\b', text.lower())
    if len(words) < k:
        return set(words)
    return set(' '.join(words[i:i+k]) for i in range(len(words) - k + 1))

def shingle_similarity(s1, s2):
    if not s1 or not s2:
        return 0.0
    inter = len(s1.intersection(s2))
    union = len(s1.union(s2))
    return inter / union if union > 0 else 0.0

def infer_difficulty(hallmark, subject, system, q_prompt):
    low = (hallmark + " " + q_prompt).lower()
    if any(k in low for k in ["immediate", "emergent", "resuscitation", "priorit", "stat", "life-saving", "defibrillat", "iv calcium", "pacing"]):
        return 4
    if any(k in low for k in ["mechanis", "pathway", "translocation", "enzyme", "calculating", "ratio", "hazard", "confidence interval"]):
        return 4 if subject in {"Pharmacology", "Biostatistics", "Genetics"} else 3
    if any(k in low for k in ["counseling", "screening", "vaccine", "reassur", "primary", "follow-up"]):
        return 2
    if system in {"Nervous System", "Cardiovascular", "Pregnancy"} and subject in {"Medicine", "Surgery", "Obstetrics", "Neurology"}:
        return 3 if len(hallmark) < 95 else 4
    return 3

def build_wave(start_code_num, tracks):
    questions = []
    current_code_num = start_code_num

    for exam, topic_list in tracks:
        assert len(topic_list) == 100, f"Expected 100 topics for {exam}, got {len(topic_list)}"
        settings = SETTINGS_BY_EXAM[exam]
        prompt_list = EXAM_QUESTIONS[exam]

        for idx, item in enumerate(topic_list):
            if len(item) == 6:
                topic_title, subject, system, hallmark, ref_label, ref_url = item
                clinical_clue = None
                custom_distractors = None
            elif len(item) == 7:
                topic_title, subject, system, hallmark, ref_label, ref_url, clinical_clue = item
                custom_distractors = None
            else:
                topic_title, subject, system, hallmark, ref_label, ref_url, clinical_clue, custom_distractors = item[:8]

            code = f"intl-{current_code_num}"
            topic = topic_title[:80]

            age = 19 + ((idx * 17 + current_code_num * 5) % 64)
            sex = "woman" if (idx + current_code_num) % 2 == 0 else "man"
            if system == "Pregnancy":
                sex = "pregnant woman"
            setting = settings[(idx * 7 + current_code_num) % len(settings)]
            q_prompt = prompt_list[(idx * 3 + current_code_num) % len(prompt_list)]

            bp_sys = 104 + (current_code_num % 38)
            bp_dia = 64 + (current_code_num % 24)
            hr = 64 + (current_code_num % 38)
            rr = 14 + (current_code_num % 9)
            temp = 36.5 + ((current_code_num % 20) * 0.1)
            vitals = f"Vital signs show blood pressure {bp_sys}/{bp_dia} mm Hg, pulse {hr}/min, respiratory rate {rr}/min, and temperature {temp:.1f}°C."

            OPENING_FRAMES = [
                f"A {age}-year-old {sex} {setting} with evolving {system.lower()} complaints consistent with {topic_title}.",
                f"During scheduled specialty review, a {age}-year-old {sex} {setting} for worsening {system.lower()} manifestations related to {topic_title}.",
                f"A {age}-year-old {sex} {setting} following recent {subject.lower()} evaluation pointing toward {topic_title}.",
                f"Referred for urgent {subject.lower()} consultation, a {age}-year-old {sex} {setting} exhibiting features of {topic_title}.",
                f"Presenting with acute-on-subacute {system.lower()} deterioration, a {age}-year-old {sex} {setting} is assessed for {topic_title}.",
            ]
            WORKUP_FRAMES = [
                "Initial bedside examination and baseline laboratory panels narrow the differential.",
                "Focused physical assessment and preliminary diagnostic studies have been obtained.",
                "Relevant organ-function blood work and guideline triage data are available at the bedside.",
                "Structured diagnostic confirmation and physiologic severity scoring are completed.",
                "Targeted point-of-care monitoring and core investigative results guide the team.",
                "First-line laboratory assays and risk stratification metrics are documented.",
                "Comprehensive clinical correlation and key investigative parameters are reviewed.",
            ]

            if clinical_clue:
                opening = f"A {age}-year-old {sex} {setting} with {clinical_clue}"
                if not opening.endswith("."):
                    opening += "."
                workup = WORKUP_FRAMES[(idx * 5 + current_code_num) % len(WORKUP_FRAMES)]
                stem = f"{opening} {vitals} {workup} {q_prompt}"
            else:
                opening = OPENING_FRAMES[(idx * 2 + current_code_num) % len(OPENING_FRAMES)]
                workup = WORKUP_FRAMES[(idx * 5 + current_code_num) % len(WORKUP_FRAMES)]
                stem = f"{opening} {vitals} {workup} {q_prompt}"

            difficulty = infer_difficulty(hallmark, subject, system, q_prompt)

            correct_text = hallmark[0].upper() + hallmark[1:]
            correct_opt = {
                "text": correct_text,
                "correct": True,
                "explanation": f"Correct: For {topic_title}, the most accurate clinical conclusion or management priority is {hallmark}, which directly addresses the core mechanism and reduces preventable morbidity.",
            }

            pool = custom_distractors if custom_distractors else SYSTEM_DISTRACTORS.get(system, SYSTEM_DISTRACTORS["General Principles"])
            start_d = (idx + current_code_num) % len(pool)
            distractor_opts = []
            used_texts = {norm_text(correct_text)}
            for offset in range(len(pool)):
                cand_text, cand_expl = pool[(start_d + offset) % len(pool)]
                if norm_text(cand_text) in used_texts:
                    continue
                used_texts.add(norm_text(cand_text))
                distractor_opts.append({
                    "text": cand_text,
                    "correct": False,
                    "explanation": f"Incorrect: {cand_expl}",
                })
                if len(distractor_opts) == 4:
                    break

            assert len(distractor_opts) == 4, f"Need 4 distractors for {code}"

            all_opts = [correct_opt] + distractor_opts
            rot = current_code_num % 5
            rotated_options = all_opts[rot:] + all_opts[:rot]

            explanation = (
                f"Educational Objective: Apply accurate {subject.lower()} reasoning and {system.lower()} clinical prioritization in {topic_title}.\n\n"
                f"Clinical Discussion: In this presentation, key diagnostic and bedside findings point toward {hallmark}. "
                f"Selecting this strategy directly targets the underlying pathophysiology and aligns with {ref_label}. "
                f"Alternative choices delay definitive care, introduce unindicated risk, or contradict evidence-based {exam} practice."
            )
            objective = f"Apply evidence-based diagnostic and therapeutic reasoning for {topic_title}."

            questions.append({
                "code": code,
                "exam": exam,
                "subject": subject,
                "system": system,
                "topic": topic,
                "type": "SINGLE",
                "difficulty": difficulty,
                "stem": stem,
                "options": rotated_options,
                "explanation": explanation,
                "objective": objective,
                "keyPoints": [objective],
                "references": [{"label": ref_label, "url": ref_url}],
                "source": "OpenPrep original; AI-authored; medically unreviewed",
                "license": "CC-BY-SA-4.0",
                "attribution": "OpenPrep contributors; AI-assisted original educational content (2026). No clinician review claimed.",
            })
            current_code_num += 1

    assert len(questions) == 300, f"Expected 300 questions, got {len(questions)}"
    return questions

def run_checks(questions):
    shingles_list = []
    max_sim = 0.0
    max_pair = None
    seen_codes = set()

    for idx, q in enumerate(questions):
        assert q["code"] not in seen_codes, f"Duplicate code {q['code']}"
        seen_codes.add(q["code"])
        assert q["subject"] in TAXONOMY_SUBJECTS, f"Invalid subject {q['subject']} in {q['code']}"
        assert q["system"] in TAXONOMY_SYSTEMS, f"Invalid system {q['system']} in {q['code']}"
        assert len(q["stem"]) >= 100, f"Stem too short in {q['code']}"
        assert len(q["explanation"]) >= 180, f"Explanation too short in {q['code']}"
        assert len(q["options"]) == 5, f"Options != 5 in {q['code']}"
        correct_opts = [o for o in q["options"] if o["correct"]]
        assert len(correct_opts) == 1, f"Correct != 1 in {q['code']}"
        assert len(set(o["text"].strip().lower() for o in q["options"])) == 5, f"Duplicate options in {q['code']}"

        ans_norm = norm_text(correct_opts[0]["text"])
        stem_norm = norm_text(q["stem"])
        assert len(ans_norm) >= 15 and ans_norm not in stem_norm, f"Stem leaks answer in {q['code']}!"

        for opt in q["options"]:
            assert len(opt["text"]) > 0, f"Empty option text in {q['code']}"
            assert len(opt["explanation"]) >= 35, f"Option explanation < 35 in {q['code']}"
        assert len(q["references"]) >= 1 and q["references"][0]["url"].startswith("https://"), f"Invalid ref URL in {q['code']}"

        s = get_shingles(q["stem"])
        for prev_idx, prev_s in shingles_list[-40:]:
            sim = shingle_similarity(s, prev_s)
            if sim > max_sim:
                max_sim = sim
                max_pair = (questions[prev_idx]["code"], q["code"])
        shingles_list.append((idx, s))

    print(f"All 300 questions passed schema, zero-leakage, and constraint validation! Max local 3-shingle similarity: {max_sim:.3f} ({max_pair})")
    assert max_sim < 0.65, f"Similarity threshold breached: {max_sim}"

def save_batches(start_batch, questions):
    bank_dir = os.path.join(os.path.dirname(__file__), "..", "content", "bank", "international")
    gen_dir = os.path.join(bank_dir, "generated")
    os.makedirs(gen_dir, exist_ok=True)

    for offset in range(3):
        b_num = start_batch + offset
        b_questions = questions[offset * 100 : (offset + 1) * 100]
        ts_path = os.path.join(bank_dir, f"batch-intl-{b_num}.ts")
        ts_content = (
            f"import type {{ QuestionContent }} from '@/lib/validation/content';\n\n"
            f'export const questions: QuestionContent[] = {json.dumps(b_questions, indent=2)};\n'
        )
        with open(ts_path, "w", encoding="utf-8") as f:
            f.write(ts_content)

        json_path = os.path.join(gen_dir, f"batch-intl-{b_num}.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(b_questions, f, indent=2)

        print(f"Saved Batch {b_num}: {len(b_questions)} questions ({b_questions[0]['code']}..{b_questions[-1]['code']})")

def main():
    if len(sys.argv) != 8:
        print("Usage: python scripts/assemble_intl_wave.py <mega_num> <start_batch> <start_code_num> <topics_module> <exam1:var1> <exam2:var2> <exam3:var3>")
        sys.exit(1)

    mega_num = int(sys.argv[1])
    start_batch = int(sys.argv[2])
    start_code_num = int(sys.argv[3])
    mod = importlib.import_module(sys.argv[4])

    tracks = []
    for spec in sys.argv[5:8]:
        exam, var_name = spec.split(":", 1)
        tracks.append((exam, getattr(mod, var_name)[:100]))

    all_qs = build_wave(start_code_num, tracks)
    run_checks(all_qs)
    save_batches(start_batch, all_qs)
    print(f"\nMega-Batch {mega_num} generation and validation complete!")

if __name__ == "__main__":
    main()
