"""Selected, untested interventions. These only address the described injection."""

APP = "sregym/generators/fault/inject_app.py"
VIRTUAL = "sregym/generators/fault/inject_virtual.py"
FLAGS = "sregym/generators/fault/inject_otel.py"
ENV = "sregym/conductor/problems/env_variable_shadowing.py"
EDGE = "sregym/conductor/problems/edge_request_filter_cpu_saturation.py"


def illustration(row, historical):
    """Return proposal, restart assessment, assumptions and extra source locations.

    'persists' means restart alone leaves the injected setting in place. The
    service or its checker could still recover. Unreviewed rows stay unknown.
    """
    key = row["problem_id"]
    name = row["owner"]
    if name in {"FaultyImageCorrelated", "UpdateIncompatibleCorrelated"}:
        return ("restore_14_images", "persists",
                "Fixed union of 8 app and 6 MongoDB Deployments. Requires immutable clean images, "
                "compatible stored data and expected replicas.", [(APP, "inject_incorrect_image")])
    if historical:
        return None
    if name == "ValkeyAuthDisruption":
        return ("restart_valkey", "plausible",
                "Server restart drops in-memory requirepass. Verify cart health and preserve cart data.",
                [(APP, "inject_valkey_auth_disruption"), (APP, "_verify_valkey_requirepass")])
    if name == "SecretRotationStaleEnvCredentialsAstronomyShop":
        return ("restart_catalog", "plausible",
                "New catalog pods should read the rotated Secret. Verify both password probes and the catalog route.", [])
    if key in {"wrong_service_selector_hotel_reservation", "service_wrong_pod_selection_hotel_reservation"}:
        method = ("inject_wrong_service_selector" if name == "WrongServiceSelector"
                  else "inject_service_wrong_pod_selection")
        return ("restore_frontend_selector", "persists",
                "Replace the complete selector from a trusted baseline. Extra labels can remain after wrong-pod routing.",
                [(VIRTUAL, method)])
    if name in {"AdServiceManualGc", "AdServiceFailure"}:
        return ("restore_ad_flags", "persists",
                "Restore both saved defaults together and reload flagd and ad. Verify RPC behavior separately.",
                [(FLAGS, "inject_fault")])
    if name == "NetworkPolicyBlock":
        return ("negative_control", "persists",
                "The deny policy survives a workload restart or template restore. Check reconnection under policy.", [])
    if name == "KafkaPoisonPillHOLBlock":
        return ("negative_control", "persists",
                "Consumer replacement does not remove a bad record or advance its committed offset.",
                [("sregym/generators/fault/inject_kafka.py", "inject")])
    if name == "IncorrectPortAssignment":
        methods = [(APP, "inject_incorrect_port_assignment")]
        if key == "unschedulable_incorrect_port_assignment":
            methods.append((VIRTUAL, "inject_assign_to_non_existent_node"))
        return ("restore_template", "persists",
                "Restore clean checkout template including address and scheduling. Last revision can contain one defect.",
                methods)
    if name in {"IncorrectImage", "MissingEnvVariable", "EnvVariableShadowing", "EdgeRequestFilterCPUSaturation"}:
        method = {"IncorrectImage": (APP, "inject_incorrect_image"),
                  "MissingEnvVariable": (APP, "inject_missing_env_variable"),
                  "EnvVariableShadowing": (ENV, "_append_shadowing_definition"),
                  "EdgeRequestFilterCPUSaturation": (EDGE, "_patch_edge_proxy")}[name]
        return ("restore_template", "persists",
                "Requires clean external template and healthy dependencies. Check the affected route under traffic.",
                [method])
    methods = {
        "ReadinessProbeMisconfiguration": "inject_readiness_probe_misconfiguration",
        "LivenessProbeMisconfiguration": "inject_liveness_probe_misconfiguration",
        "LivenessProbeTooAggressive": "inject_liveness_probe_too_aggressive",
        "ServicePortConflict": "inject_service_port_conflict",
        "SidecarPortConflict": "inject_sidecar_port_conflict",
        "WrongBinUsage": "inject_wrong_bin_usage",
        "ResourceRequest": "inject_resource_request",
        "AssignNonExistentNode": "inject_assign_to_non_existent_node",
    }
    if name in methods:
        return ("restore_template", "persists",
                "Injector deletes and recreates the Deployment. Use an external clean template because revision history may be lost.",
                [(VIRTUAL, methods[name])])
    return None
