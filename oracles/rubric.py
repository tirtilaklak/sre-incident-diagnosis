"""AI-assisted source annotations of the selected evaluate() methods at the two pinned revisions.

Keys are exact ordered check lists, including compound children. One category
per row summarizes the highest-level observation. See README for exclusions.
"""

F17 = "CompoundedOracle|WorkloadOracle"
F22 = "CompoundedOracle|TrainTicketMitigationOracle|WorkloadOracle"
BOTH = "CompoundedOracle|IncorrectPortAssignmentMitigationOracle|AssignNonExistentNodeMitigationOracle"

# Categories in this table describe the tested predicate, not the injected cause.
BOTH_VERSIONS = {
    "AssignNonExistentNodeMitigationOracle": ("health", "Pod name prefix present and pod/container health"),
    "SustainedReadinessOracle": ("health", "Pod and container readiness over a sustained window"),
    "MissingCmKeyMitigationOracle": ("configuration", "Presence of expected ConfigMap keys"),
    "MissingEnvVariableMitigationOracle": ("configuration", "Expected environment value and pod health"),
    "TargetPortMisconfigMitigationOracle": ("configuration", "Service targetPort matches 9090 and containers healthy"),
    "InvalidAffinityMitigationOracle": ("configuration", "Bad toleration effect absent from inspected TiDB objects"),
    "NonExistentStorageClassMitigationOracle": ("configuration", "Bad storage class absent from TiDB resource and claims"),
    "OverloadReplicasMitigationOracle": ("configuration", "TiDB requested replica count differs from 100000"),
    "SecurityContextMitigationOracle": ("configuration", "TiDB custom resource runAsUser differs from -1"),
    "WrongUpdateStrategyMitigationOracle": ("configuration", "TiDB update strategy differs from injected literal"),
    "ImbalanceMitigationOracle": ("cpu", "Peak pod CPU relative to peers when multiple values available"),
    F17: ("application", "All returned workload entries report ok"),
}

V1_CHECKS = {
    **BOTH_VERSIONS,
    "MitigationOracle": ("health", "Nonempty pod list and pod/container health after rollout wait"),
    "AlertOracle": ("alerts", "No firing namespace alerts during polling. Some query errors yield an empty list"),
    "DNSResolutionMitigationOracle": ("connectivity", "getent hosts output for service names in selected pod"),
    "ServiceEndpointMitigationOracle": ("health", "At least one ready endpoint per listed Service"),
    "IncorrectImageMitigationOracle": ("configuration", "First template container image differs from injected literal per target"),
    "ScalePodZeroMitigationOracle": ("configuration", "One desired and available replica plus container health"),
    "IngressMisrouteMitigationOracle": ("configuration", "Ingress path and expected backend name"),
    "NetworkPolicyMitigationOracle": ("configuration", "Named policy lookup returns 404"),
    "NamespaceMemoryLimitMitigationOracle": ("configuration", "Memory quota key absent and matching pod ready"),
    "WrongBinMitigationOracle": ("configuration", "Expected command membership in template command"),
    "ValkeyAuthMitigation": ("configuration", "Parsed CONFIG GET requirepass output checked for empty password"),
    "IncorrectPortAssignmentMitigationOracle": ("configuration", "Port in dependency environment variable"),
    BOTH: ("configuration", "Dependency environment port plus target pod presence and pod health"),
    "RollingUpdateMitigationOracle": ("resilience", "Positive availableReplicas sample after induced rollout"),
}

CURRENT_CHECKS = {
    **BOTH_VERSIONS,
    "MitigationOracle": ("health", "Rollouts and pod health plus baseline object names and required ConfigMap references"),
    "AlertOracle": ("alerts", "Sustained absence of new non-excluded firing alerts in namespace"),
    "DNSResolutionMitigationOracle": ("connectivity", "Rollout plus DNS lookup and TCP to Service"),
    "ServiceEndpointMitigationOracle": ("connectivity", "Deployment rollout, endpoint ownership and TCP"),
    "IncorrectImageMitigationOracle": ("configuration", "Normalized injected image absent plus stable rollout and restarts for 30 s"),
    "ScalePodZeroMitigationOracle": ("configuration", "One desired replica plus rollout and container health"),
    "IngressMisrouteMitigationOracle": ("application", "Baseline health and repeated valid HTTP responses through Ingress"),
    "NetworkPolicyMitigationOracle": ("application", "Rollout, endpoints, TCP and frontend recommendations response"),
    "NamespaceMemoryLimitMitigationOracle": ("connectivity", "Memory quotas, rollout, endpoints and fresh pod admission with TCP"),
    "WrongBinMitigationOracle": ("configuration", "Configured executable and successful rollout"),
    "ValkeyAuthMitigation": ("connectivity", "Clear requirepass, unauthenticated PING and cart rollout"),
    "IncorrectPortAssignmentMitigationOracle": ("application", "Configured address, source readiness and catalog RPC"),
    BOTH: ("application", "Configured catalog RPC without separate source readiness gate plus pod health check"),
    "RollingUpdateMitigationOracle": ("resilience", "Availability-preserving strategy and controlled rollout with availability checks"),
    "ReadinessProbeMitigationOracle": ("connectivity", "Rollout, ready current endpoint and TCP"),
    "DuplicatePVCMountsMitigationOracle": ("application", "Rollout and HTTP content from a ready current pod IP"),
    "EnvVariableShadowingMitigationOracle": ("application", "Environment shadowing absent, rollout, endpoints and frontend HTTP"),
    "ImageSlowLoadOracle": ("application", "Fresh product image success and latency"),
    "ProductCatalogImageMitigationOracle": ("application", "Image and rollout checks plus valid product API response"),
    F22: ("application", "Train Ticket inherits baseline health and adds workload entries via compound check"),
    "KubeletCrashMitigationOracle": ("application", "Serving pods, endpoints, records, cart, product, checkout and workload health"),
    "CronJobSidecarBlocksCompletionMitigationOracle": ("resilience", "Fresh controlled job, record forwarding, completion, stale jobs and health"),
    "EdgeRequestFilterMitigationOracle": ("application", "Known bad rule inactive, rollout, endpoints, crafted and ordinary HTTP probes"),
    "MutatingWebhookResourceLimitsMitigationOracle": ("resilience", "Fresh pod memory matches template, stable endpoint and application health"),
    "FinalizerDeadlockControllerMitigationOracle": ("resilience", "Blocked ConfigMap removed, fresh controller work completed and app healthy"),
    "DataPlaneProgressOracle": ("resilience", "Valid Kafka processing and offset progress including after consumer replacement"),
    "InternalTrafficPolicyMitigationOracle": ("connectivity", "Health, endpoint coverage for Local policy and TCP from selected node"),
    "WrongPodSelectionMitigationOracle": ("connectivity", "Two rollouts, endpoint ownership and TCP"),
    "SecretRotationStaleEnvMitigation": ("application", "Fresh catalog pods, rotated secret, old/new PostgreSQL auth and product probe"),
    "SearchRateRetryMitigationOracle": ("resilience", "Recovery metrics and policy bounds around a repeated load trigger"),
}


def observation(row, historical):
    table = V1_CHECKS if historical else CURRENT_CHECKS
    category, details = table[row["checks"]]
    if not historical and row["problem_id"] in {"capacity_decrease_rpc_retry_storm", "gc_capacity_degradation"}:
        details += ". HighRequestRate excluded"
    return dict(category=category, observes=details)
