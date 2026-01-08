from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field, ConfigDict


class GitLabNamespace(BaseModel):
    """Namespace information for a GitLab project."""
    id: int
    name: str
    path: str
    kind: str
    full_path: str
    parent_id: Optional[int] = None
    avatar_url: Optional[str] = None
    web_url: str


class GitLabContainerExpirationPolicy(BaseModel):
    """Container expiration policy settings."""
    cadence: str
    enabled: bool
    keep_n: int
    name_regex: str
    name_regex_keep: Optional[str] = None
    next_run_at: str
    older_than: str


class GitLabPermissions(BaseModel):
    """Project permissions."""
    group_access: Optional[Dict[str, Any]] = None
    project_access: Optional[Dict[str, Any]] = None


class GitLabLinks(BaseModel):
    """Project API links."""
    self: str
    issues: str
    merge_requests: str
    repo_branches: str
    labels: str
    events: str
    members: str
    cluster_agents: str


class GitLabProject(BaseModel):
    """Pydantic model for GitLab project."""
    id: int
    name: str
    name_with_namespace: str
    path: str
    path_with_namespace: str
    description: Optional[str] = None
    description_html: str = ""
    visibility: str
    web_url: str
    http_url_to_repo: str
    ssh_url_to_repo: str
    default_branch: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    last_activity_at: datetime
    archived: bool = False
    star_count: int = 0
    forks_count: int = 0
    open_issues_count: int = 0
    topics: List[str] = Field(default_factory=list)
    tag_list: List[str] = Field(default_factory=list)

    # Namespace
    namespace: GitLabNamespace
    creator_id: int

    # URLs
    readme_url: Optional[str] = None
    avatar_url: Optional[str] = None

    # Import/Export
    import_status: str
    import_error: Optional[str] = None
    import_type: Optional[str] = None
    import_url: Optional[str] = None

    # Repository settings
    repository_storage: str
    repository_object_format: str
    empty_repo: bool

    # Access levels
    analytics_access_level: str
    builds_access_level: str
    container_registry_access_level: str
    environments_access_level: str
    feature_flags_access_level: str
    forking_access_level: str
    infrastructure_access_level: str
    issues_access_level: str
    merge_requests_access_level: str
    model_experiments_access_level: str
    model_registry_access_level: str
    monitor_access_level: str
    pages_access_level: str
    releases_access_level: str
    repository_access_level: str
    security_and_compliance_access_level: str
    snippets_access_level: str
    wiki_access_level: str

    # Feature flags
    issues_enabled: bool = True
    merge_requests_enabled: bool = True
    wiki_enabled: bool = True
    jobs_enabled: bool = True
    snippets_enabled: bool = True
    container_registry_enabled: bool = True
    service_desk_enabled: bool = False
    packages_enabled: bool = True
    lfs_enabled: bool = True
    shared_runners_enabled: bool = True
    group_runners_enabled: bool = True
    public_jobs: bool = True
    emails_disabled: bool = False
    emails_enabled: bool = True

    # CI/CD settings
    auto_devops_enabled: bool = False
    auto_devops_deploy_strategy: str
    auto_cancel_pending_pipelines: str
    build_git_strategy: str
    build_timeout: int
    ci_config_path: Optional[str] = None
    ci_default_git_depth: int
    ci_delete_pipelines_in_seconds: Optional[int] = None
    ci_forward_deployment_enabled: bool
    ci_forward_deployment_rollback_allowed: bool
    ci_job_token_scope_enabled: bool
    ci_pipeline_variables_minimum_override_role: str
    ci_push_repository_for_job_token_allowed: bool
    ci_separated_caches: bool
    ci_allow_fork_pipelines_to_run_in_parent_project: bool
    ci_id_token_sub_claim_components: List[str]
    runners_token: str
    runner_token_expiration_interval: Optional[int] = None

    # Merge request settings
    merge_method: str
    allow_merge_on_skipped_pipeline: Optional[bool] = None
    only_allow_merge_if_all_discussions_are_resolved: bool
    only_allow_merge_if_pipeline_succeeds: bool
    remove_source_branch_after_merge: bool
    printing_merge_request_link_enabled: bool
    resolve_outdated_diff_discussions: bool
    can_create_merge_request_in: bool
    squash_option: str
    autoclose_referenced_issues: bool

    # Templates
    merge_commit_template: Optional[str] = None
    squash_commit_template: Optional[str] = None
    issue_branch_template: Optional[str] = None
    suggestion_commit_message: Optional[str] = None

    # Regex settings
    merge_request_title_regex: Optional[str] = None
    merge_request_title_regex_description: Optional[str] = None

    # Other settings
    request_access_enabled: bool
    max_artifacts_size: Optional[int] = None
    keep_latest_artifact: bool
    restrict_user_defined_variables: bool
    enforce_auth_checks_on_uploads: bool
    warn_about_potentially_unwanted_characters: bool
    marked_for_deletion_at: Optional[str] = None
    marked_for_deletion_on: Optional[str] = None

    # Service desk
    service_desk_address: Optional[str] = None

    # Container expiration policy
    container_expiration_policy: Optional[GitLabContainerExpirationPolicy] = None

    # Permissions
    permissions: Optional[GitLabPermissions] = None

    # Shared groups
    shared_with_groups: List[Any] = Field(default_factory=list)

    # Links
    links: Optional[GitLabLinks] = Field(None, alias="_links")

    model_config = ConfigDict(populate_by_name=True)


class GitLabCommit(BaseModel):
    """Commit information for a GitLab branch."""
    id: str
    short_id: str
    title: str
    message: str
    author_name: str
    author_email: str
    authored_date: str
    committer_name: str
    committer_email: str
    committed_date: str
    created_at: str
    parent_ids: List[str]
    web_url: str
    trailers: Dict[str, Any] = Field(default_factory=dict)
    extended_trailers: Dict[str, Any] = Field(default_factory=dict)


class GitLabBranch(BaseModel):
    """Branch information from GitLab API."""
    name: str
    commit: GitLabCommit
    merged: bool
    protected: bool
    default: bool
    developers_can_push: bool
    developers_can_merge: bool
    can_push: bool
    web_url: str

    model_config = ConfigDict(populate_by_name=True)


class GitLabUser(BaseModel):
    """User information from GitLab API."""
    id: int
    username: str
    name: str
    state: str
    locked: bool
    avatar_url: Optional[str] = None
    web_url: str
    public_email: Optional[str] = None


class GitLabMergeRequestReferences(BaseModel):
    """Merge request reference information."""
    short: str
    relative: str
    full: str


class GitLabTaskCompletionStatus(BaseModel):
    """Task completion status for merge requests."""
    count: int
    completed_count: int


class GitLabTimeStats(BaseModel):
    """Time tracking statistics for merge requests."""
    time_estimate: int
    total_time_spent: int
    human_time_estimate: Optional[str] = None
    human_total_time_spent: Optional[str] = None


class GitLabMergeRequest(BaseModel):
    """Merge request information from GitLab API."""
    id: int
    iid: int
    project_id: int
    title: str
    description: str
    state: str
    created_at: str
    updated_at: str
    merged_by: Optional[GitLabUser] = None
    merge_user: Optional[GitLabUser] = None
    merged_at: Optional[str] = None
    prepared_at: Optional[str] = None
    closed_by: Optional[GitLabUser] = None
    closed_at: Optional[str] = None
    target_branch: str
    source_branch: str
    user_notes_count: int
    upvotes: int
    downvotes: int
    author: GitLabUser
    assignee: Optional[GitLabUser] = None
    assignees: List[GitLabUser] = Field(default_factory=list)
    reviewers: List[GitLabUser] = Field(default_factory=list)
    source_project_id: int
    target_project_id: int
    labels: List[str] = Field(default_factory=list)
    draft: bool
    work_in_progress: bool
    milestone: Optional[Dict[str, Any]] = None
    merge_when_pipeline_succeeds: bool
    merge_status: str
    detailed_merge_status: str
    sha: str
    merge_commit_sha: Optional[str] = None
    squash_commit_sha: Optional[str] = None
    discussion_locked: Optional[bool] = None
    should_remove_source_branch: Optional[bool] = None
    force_remove_source_branch: Optional[bool] = None
    reference: str
    references: GitLabMergeRequestReferences
    web_url: str
    time_stats: GitLabTimeStats
    squash: bool
    squash_on_merge: Optional[bool] = None
    task_completion_status: GitLabTaskCompletionStatus
    has_conflicts: bool
    blocking_discussions_resolved: bool
    merge_after: Optional[str] = None
    imported: bool
    imported_from: str

    model_config = ConfigDict(populate_by_name=True)


class GitLabPipeline(BaseModel):
    """CI/CD Pipeline information from GitLab API."""
    id: int
    iid: int
    project_id: int
    sha: str
    ref: str
    status: str
    source: str
    created_at: str
    updated_at: str
    web_url: str
    name: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)


class GitLabJob(BaseModel):
    """CI/CD Job information from GitLab API."""
    id: int
    name: str
    status: str
    stage: str
    created_at: str
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    duration: Optional[float] = None
    queued_duration: Optional[float] = None
    web_url: str
    commit: Optional[GitLabCommit] = None
    pipeline: Optional[Dict[str, Any]] = None
    allow_failure: bool = False
    failure_reason: Optional[str] = None
    tag_list: List[str] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class GitLabIssueLinks(BaseModel):
    """Issue API links."""
    self: str
    notes: str
    award_emoji: str
    project: str
    closed_as_duplicate_of: Optional[str] = None


class GitLabIssueReferences(BaseModel):
    """Issue reference information."""
    short: str
    relative: str
    full: str


class GitLabIssue(BaseModel):
    """Issue information from GitLab API."""
    id: int
    iid: int
    project_id: int
    title: str
    description: Optional[str] = None
    state: str
    created_at: str
    updated_at: str
    closed_at: Optional[str] = None
    closed_by: Optional[GitLabUser] = None
    labels: List[str] = Field(default_factory=list)
    milestone: Optional[Dict[str, Any]] = None
    assignee: Optional[GitLabUser] = None
    assignees: List[GitLabUser] = Field(default_factory=list)
    author: GitLabUser
    type: str
    issue_type: str
    confidential: bool
    severity: str
    discussion_locked: Optional[bool] = None
    due_date: Optional[str] = None
    has_tasks: bool
    task_status: str = ""
    task_completion_status: GitLabTaskCompletionStatus
    time_stats: GitLabTimeStats
    references: GitLabIssueReferences
    moved_to_id: Optional[int] = None
    service_desk_reply_to: Optional[str] = None
    upvotes: int
    downvotes: int
    user_notes_count: int
    merge_requests_count: int
    web_url: str
    imported: bool
    imported_from: str
    links: Optional[GitLabIssueLinks] = Field(None, alias="_links")

    model_config = ConfigDict(populate_by_name=True)


class GitLabNote(BaseModel):
    """Note/comment information from GitLab API."""
    id: int
    type: Optional[str] = None
    body: str
    attachment: Optional[str] = None
    author: GitLabUser
    created_at: str
    updated_at: str
    system: bool
    noteable_id: int
    noteable_type: str
    project_id: int
    resolvable: bool
    resolved: Optional[bool] = None
    resolved_by: Optional[GitLabUser] = None
    resolved_at: Optional[str] = None
    confidential: bool
    internal: bool
    noteable_iid: Optional[int] = None
    commands_changes: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(populate_by_name=True)
