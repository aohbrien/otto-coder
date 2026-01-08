import logging
import os
from dataclasses import dataclass
from typing import Optional, List

import aiohttp

from research.gitlab_client_models import GitLabProject, GitLabBranch, GitLabMergeRequest, GitLabPipeline, GitLabJob, \
    GitLabIssue, GitLabCommit, GitLabNote

LOGGER = logging.getLogger(__name__)


@dataclass
class GitlabClientConfig:
    base_url: str = "https://gitlab.com"
    token: Optional[str] = None

    @classmethod
    def from_env(cls) -> "GitlabClientConfig":
        """Load configuration from environment variables."""
        return cls(
            base_url=os.getenv("GITLAB_URL", "https://gitlab.com"),
            token=os.getenv("GITLAB_TOKEN")
        )

    def validate(self) -> None:
        """Validate the configuration."""
        if not self.token:
            raise ValueError("GitLab token is required. Set GITLAB_TOKEN environment variable.")


class GitlabClient:
    def __init__(self, config: Optional[GitlabClientConfig] = None):
        self.config = config or GitlabClientConfig.from_env()
        self.config.validate()
        self.base_url = self.config.base_url
        self.headers = {
            "PRIVATE-TOKEN": self.config.token,
            "Content-Type": "application/json"
        }

    async def _paginated_get(
        self,
        session: aiohttp.ClientSession,
        url: str,
        per_page: int = 100,
        max_pages: Optional[int] = None
    ) -> List[dict]:
        """Helper method to handle paginated GET requests to GitLab API.
        
        Args:
            session: Active aiohttp session
            url: API endpoint URL
            per_page: Number of items per page (max 100)
            max_pages: Maximum number of pages to fetch (None for all)
            
        Returns:
            List of all items across all pages
        """
        all_items = []
        page = 1
        
        while True:
            params = {
                "per_page": min(per_page, 100),
                "page": page
            }
            
            async with session.get(url, headers=self.headers, params=params) as response:
                response.raise_for_status()
                data = await response.json()
                
                # If no data, we've reached the end
                if not data:
                    break
                    
                all_items.extend(data)
                LOGGER.debug(f"Fetched page {page} with {len(data)} items from {url}")
                
                # Check if we should continue
                if max_pages and page >= max_pages:
                    break
                    
                # Check if there are more pages
                total_pages = response.headers.get('X-Total-Pages')
                if total_pages and page >= int(total_pages):
                    break
                    
                page += 1
                
        return all_items

    async def list_projects(self, per_page: int = 100, max_pages: Optional[int] = None) -> List[GitLabProject]:
        """List all accessible projects for the authenticated user with pagination support.

        Args:
            per_page: Number of projects per page (max 100)
            max_pages: Maximum number of pages to fetch (None for all pages)

        Returns:
            List of GitLabProject models
        """
        url = f"{self.base_url}/api/v4/projects"
        
        async with aiohttp.ClientSession() as session:
            try:
                data = await self._paginated_get(session, url, per_page, max_pages)
                projects = [GitLabProject(**project_data) for project_data in data]
                LOGGER.info(f"Successfully fetched {len(projects)} projects")
                return projects
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to list projects: {e}")
                raise

    async def get_project(self, project_id: str) -> GitLabProject:
        """Fetch project details from GitLab.

        Args:
            project_id: The project ID or URL-encoded path

        Returns:
            GitLabProject model containing project information
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    project = GitLabProject(**data)
                    LOGGER.info(f"Successfully fetched project: {project.name}")
                    return project
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to fetch project {project_id}: {e}")
                raise

    async def get_project_issues(self, project_id: str) -> List[GitLabIssue]:
        """Get all issues for a project.

        Args:
            project_id: The project ID or URL-encoded path

        Returns:
            List of GitLabIssue models
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/issues"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    issues = [GitLabIssue(**issue_data) for issue_data in data]
                    LOGGER.info(f"Successfully fetched {len(issues)} issues for project {project_id}")
                    return issues
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to fetch issues for project {project_id}: {e}")
                raise

    async def list_branches(self, project_id: str) -> List[GitLabBranch]:
        """List branches for a given project.

        Args:
            project_id: The project ID or URL-encoded path

        Returns:
            List of GitLabBranch models
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/repository/branches"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    branches = [GitLabBranch(**branch_data) for branch_data in data]
                    LOGGER.info(f"Successfully fetched {len(branches)} branches for project {project_id}")
                    return branches
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to list branches for project {project_id}: {e}")
                raise

    async def list_merge_requests(self, project_id: str) -> List[GitLabMergeRequest]:
        """List merge requests for a given project.

        Args:
            project_id: The project ID or URL-encoded path

        Returns:
            List of GitLabMergeRequest models
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    merge_requests = [GitLabMergeRequest(**mr_data) for mr_data in data]
                    LOGGER.info(f"Successfully fetched {len(merge_requests)} merge requests for project {project_id}")
                    return merge_requests
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to list merge requests for project {project_id}: {e}")
                raise

    async def get_merge_request_ci_pipelines(self, project_id: str, merge_request_iid: int) -> List[GitLabPipeline]:
        """Get CI pipelines for a specific merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request

        Returns:
            List of GitLabPipeline models
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/pipelines"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    pipelines = [GitLabPipeline(**pipeline_data) for pipeline_data in data]
                    LOGGER.info(
                        f"Successfully fetched {len(pipelines)} CI pipelines for MR {merge_request_iid} in project {project_id}")
                    return pipelines
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to fetch CI pipelines for MR {merge_request_iid} in project {project_id}: {e}")
                raise

    async def get_project_pipelines(self, project_id: str) -> List[GitLabPipeline]:
        """Get all CI pipelines for a project.

        Args:
            project_id: The project ID or URL-encoded path

        Returns:
            List of GitLabPipeline models
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/pipelines"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    pipelines = [GitLabPipeline(**pipeline_data) for pipeline_data in data]
                    LOGGER.info(f"Successfully fetched {len(pipelines)} pipelines for project {project_id}")
                    return pipelines
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to fetch pipelines for project {project_id}: {e}")
                raise

    async def get_pipeline_jobs(self, project_id: str, pipeline_id: int) -> List[GitLabJob]:
        """Get all jobs for a specific pipeline.

        Args:
            project_id: The project ID or URL-encoded path
            pipeline_id: The pipeline ID

        Returns:
            List of GitLabJob models
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/pipelines/{pipeline_id}/jobs"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    jobs = [GitLabJob(**job_data) for job_data in data]
                    LOGGER.info(
                        f"Successfully fetched {len(jobs)} jobs for pipeline {pipeline_id} in project {project_id}")
                    return jobs
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to fetch jobs for pipeline {pipeline_id} in project {project_id}: {e}")
                raise

    async def get_job_trace(self, project_id: str, job_id: int) -> str:
        """Get the trace/log output for a specific job.

        Args:
            project_id: The project ID or URL-encoded path
            job_id: The job ID

        Returns:
            The job's trace/log output as a string
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/jobs/{job_id}/trace"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    trace = await response.text()
                    LOGGER.info(f"Successfully fetched trace for job {job_id} in project {project_id}")
                    return trace
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to fetch trace for job {job_id} in project {project_id}: {e}")
                raise

    async def create_branch(self, project_id: str, branch_name: str, ref: str) -> GitLabBranch:
        """Create a new branch in a project.

        Args:
            project_id: The project ID or URL-encoded path
            branch_name: Name of the new branch
            ref: The branch/commit/tag name to create the branch from

        Returns:
            GitLabBranch model of the created branch
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/repository/branches"

        payload = {
            "branch": branch_name,
            "ref": ref
        }

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    branch = GitLabBranch(**data)
                    LOGGER.info(f"Successfully created branch '{branch_name}' from '{ref}' in project {project_id}")
                    return branch
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to create branch '{branch_name}' in project {project_id}: {e}")
                raise

    async def create_merge_request(
        self,
        project_id: str,
        source_branch: str,
        target_branch: str,
        title: str,
        description: str = "",
        assignee_id: Optional[int] = None,
        target_project_id: Optional[str] = None
    ) -> GitLabMergeRequest:
        """Create a new merge request.

        Args:
            project_id: The project ID or URL-encoded path
            source_branch: The source branch name
            target_branch: The target branch name
            title: The title of the merge request
            description: The description of the merge request
            assignee_id: The ID of the user to assign the MR to
            target_project_id: The target project ID (for cross-project MRs)

        Returns:
            GitLabMergeRequest model of the created merge request
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests"

        payload: dict = {
            "source_branch": source_branch,
            "target_branch": target_branch,
            "title": title,
            "description": description
        }

        if assignee_id is not None:
            payload["assignee_id"] = assignee_id

        if target_project_id is not None:
            payload["target_project_id"] = target_project_id

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    merge_request = GitLabMergeRequest(**data)
                    LOGGER.info(
                        f"Successfully created merge request '{title}' from '{source_branch}' to '{target_branch}' in project {project_id}")
                    return merge_request
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to create merge request '{title}' in project {project_id}: {e}")
                raise

    async def delete_branch(self, project_id: str, branch_name: str) -> bool:
        """Delete a branch from a project.

        Args:
            project_id: The project ID or URL-encoded path
            branch_name: Name of the branch to delete

        Returns:
            True if the branch was deleted successfully
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/repository/branches/{branch_name}"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.delete(url, headers=self.headers) as response:
                    response.raise_for_status()
                    LOGGER.info(f"Successfully deleted branch '{branch_name}' from project {project_id}")
                    return True
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to delete branch '{branch_name}' from project {project_id}: {e}")
                raise

    async def update_merge_request(
        self,
        project_id: str,
        merge_request_iid: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        target_branch: Optional[str] = None,
        assignee_id: Optional[int] = None,
        assignee_ids: Optional[List[int]] = None,
        reviewer_ids: Optional[List[int]] = None,
        labels: Optional[List[str]] = None,
        milestone_id: Optional[int] = None,
        state_event: Optional[str] = None,
        remove_source_branch: Optional[bool] = None,
        squash: Optional[bool] = None,
        discussion_locked: Optional[bool] = None
    ) -> GitLabMergeRequest:
        """Update a merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request
            title: New title for the merge request
            description: New description for the merge request
            target_branch: New target branch
            assignee_id: User ID to assign the MR to (use 0 to unassign)
            assignee_ids: List of user IDs to assign the MR to
            reviewer_ids: List of user IDs to set as reviewers
            labels: List of labels to set on the MR
            milestone_id: Milestone ID to assign (use 0 to unassign)
            state_event: State event (close or reopen)
            remove_source_branch: Whether to remove source branch after merge
            squash: Whether to squash commits when merging
            discussion_locked: Whether to lock discussions

        Returns:
            Updated GitLabMergeRequest model
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}"

        payload: dict = {}

        if title is not None:
            payload["title"] = title
        if description is not None:
            payload["description"] = description
        if target_branch is not None:
            payload["target_branch"] = target_branch
        if assignee_id is not None:
            payload["assignee_id"] = assignee_id
        if assignee_ids is not None:
            payload["assignee_ids"] = assignee_ids
        if reviewer_ids is not None:
            payload["reviewer_ids"] = reviewer_ids
        if labels is not None:
            payload["labels"] = ",".join(labels)
        if milestone_id is not None:
            payload["milestone_id"] = milestone_id
        if state_event is not None:
            payload["state_event"] = state_event
        if remove_source_branch is not None:
            payload["remove_source_branch"] = remove_source_branch
        if squash is not None:
            payload["squash"] = squash
        if discussion_locked is not None:
            payload["discussion_locked"] = discussion_locked

        async with aiohttp.ClientSession() as session:
            try:
                async with session.put(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    merge_request = GitLabMergeRequest(**data)
                    LOGGER.info(f"Successfully updated merge request {merge_request_iid} in project {project_id}")
                    return merge_request
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to update merge request {merge_request_iid} in project {project_id}: {e}")
                raise

    async def merge_merge_request(
        self,
        project_id: str,
        merge_request_iid: int,
        merge_commit_message: Optional[str] = None,
        squash_commit_message: Optional[str] = None,
        squash: Optional[bool] = None,
        should_remove_source_branch: Optional[bool] = None,
        merge_when_pipeline_succeeds: Optional[bool] = None,
        sha: Optional[str] = None
    ) -> GitLabMergeRequest:
        """Merge a merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request
            merge_commit_message: Custom merge commit message
            squash_commit_message: Custom squash commit message (used when squashing)
            squash: Whether to squash commits when merging
            should_remove_source_branch: Whether to remove source branch after merge
            merge_when_pipeline_succeeds: Whether to merge when pipeline succeeds
            sha: SHA that must match the HEAD of the source branch

        Returns:
            Merged GitLabMergeRequest model
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/merge"

        payload: dict = {}

        if merge_commit_message is not None:
            payload["merge_commit_message"] = merge_commit_message
        if squash_commit_message is not None:
            payload["squash_commit_message"] = squash_commit_message
        if squash is not None:
            payload["squash"] = squash
        if should_remove_source_branch is not None:
            payload["should_remove_source_branch"] = should_remove_source_branch
        if merge_when_pipeline_succeeds is not None:
            payload["merge_when_pipeline_succeeds"] = merge_when_pipeline_succeeds
        if sha is not None:
            payload["sha"] = sha

        async with aiohttp.ClientSession() as session:
            try:
                async with session.put(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    merge_request = GitLabMergeRequest(**data)
                    LOGGER.info(f"Successfully merged merge request {merge_request_iid} in project {project_id}")
                    return merge_request
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to merge merge request {merge_request_iid} in project {project_id}: {e}")
                raise

    async def close_merge_request(self, project_id: str, merge_request_iid: int) -> GitLabMergeRequest:
        """Close a merge request without merging.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request

        Returns:
            Closed GitLabMergeRequest model
        """
        return await self.update_merge_request(
            project_id=project_id,
            merge_request_iid=merge_request_iid,
            state_event="close"
        )

    async def reopen_merge_request(self, project_id: str, merge_request_iid: int) -> GitLabMergeRequest:
        """Reopen a closed merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request

        Returns:
            Reopened GitLabMergeRequest model
        """
        return await self.update_merge_request(
            project_id=project_id,
            merge_request_iid=merge_request_iid,
            state_event="reopen"
        )

    async def delete_merge_request(self, project_id: str, merge_request_iid: int) -> bool:
        """Delete a merge request from a project.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request

        Returns:
            True if the merge request was deleted successfully
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.delete(url, headers=self.headers) as response:
                    response.raise_for_status()
                    LOGGER.info(f"Successfully deleted merge request {merge_request_iid} from project {project_id}")
                    return True
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to delete merge request {merge_request_iid} from project {project_id}: {e}")
                raise

    async def get_merge_request_changes(self, project_id: str, merge_request_iid: int) -> dict:
        """Get the changes (diffs) for a merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request

        Returns:
            Dictionary containing the changes/diffs for the merge request
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/changes"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    LOGGER.info(
                        f"Successfully fetched changes for merge request {merge_request_iid} in project {project_id}")
                    return data
            except aiohttp.ClientError as e:
                LOGGER.error(
                    f"Failed to fetch changes for merge request {merge_request_iid} in project {project_id}: {e}")
                raise

    async def get_merge_request_commits(self, project_id: str, merge_request_iid: int) -> List[GitLabCommit]:
        """Get the commits for a merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request

        Returns:
            List of GitLabCommit models for the merge request
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/commits"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    commits = [GitLabCommit(**commit_data) for commit_data in data]
                    LOGGER.info(
                        f"Successfully fetched {len(commits)} commits for merge request {merge_request_iid} in project {project_id}")
                    return commits
            except aiohttp.ClientError as e:
                LOGGER.error(
                    f"Failed to fetch commits for merge request {merge_request_iid} in project {project_id}: {e}")
                raise

    async def get_merge_request_notes(self, project_id: str, merge_request_iid: int) -> List[GitLabNote]:
        """Get all notes/comments for a merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request

        Returns:
            List of GitLabNote models for the merge request
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/notes"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    response.raise_for_status()
                    data = await response.json()
                    notes = [GitLabNote(**note_data) for note_data in data]
                    LOGGER.info(
                        f"Successfully fetched {len(notes)} notes for merge request {merge_request_iid} in project {project_id}")
                    return notes
            except aiohttp.ClientError as e:
                LOGGER.error(
                    f"Failed to fetch notes for merge request {merge_request_iid} in project {project_id}: {e}")
                raise

    async def create_merge_request_note(
        self,
        project_id: str,
        merge_request_iid: int,
        body: str,
        confidential: Optional[bool] = None,
        internal: Optional[bool] = None,
        merge_request_diff_head_sha: Optional[str] = None
    ) -> GitLabNote:
        """Create a new note/comment on a merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request
            body: The content of the note
            confidential: Whether the note is confidential
            internal: Whether the note is internal
            merge_request_diff_head_sha: SHA of the MR diff head

        Returns:
            Created GitLabNote model
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/notes"

        payload = {"body": body}

        if confidential is not None:
            payload["confidential"] = confidential
        if internal is not None:
            payload["internal"] = internal
        if merge_request_diff_head_sha is not None:
            payload["merge_request_diff_head_sha"] = merge_request_diff_head_sha

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    note = GitLabNote(**data)
                    LOGGER.info(
                        f"Successfully created note on merge request {merge_request_iid} in project {project_id}")
                    return note
            except aiohttp.ClientError as e:
                LOGGER.error(f"Failed to create note on merge request {merge_request_iid} in project {project_id}: {e}")
                raise

    async def update_merge_request_note(
        self,
        project_id: str,
        merge_request_iid: int,
        note_id: int,
        body: str,
        confidential: Optional[bool] = None
    ) -> GitLabNote:
        """Update an existing note/comment on a merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request
            note_id: The ID of the note to update
            body: The new content of the note
            confidential: Whether the note is confidential

        Returns:
            Updated GitLabNote model
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/notes/{note_id}"

        payload = {"body": body}

        if confidential is not None:
            payload["confidential"] = confidential

        async with aiohttp.ClientSession() as session:
            try:
                async with session.put(url, headers=self.headers, json=payload) as response:
                    response.raise_for_status()
                    data = await response.json()
                    note = GitLabNote(**data)
                    LOGGER.info(
                        f"Successfully updated note {note_id} on merge request {merge_request_iid} in project {project_id}")
                    return note
            except aiohttp.ClientError as e:
                LOGGER.error(
                    f"Failed to update note {note_id} on merge request {merge_request_iid} in project {project_id}: {e}")
                raise

    async def delete_merge_request_note(
        self,
        project_id: str,
        merge_request_iid: int,
        note_id: int
    ) -> bool:
        """Delete a note/comment from a merge request.

        Args:
            project_id: The project ID or URL-encoded path
            merge_request_iid: The internal ID of the merge request
            note_id: The ID of the note to delete

        Returns:
            True if the note was deleted successfully
        """
        url = f"{self.base_url}/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/notes/{note_id}"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.delete(url, headers=self.headers) as response:
                    response.raise_for_status()
                    LOGGER.info(
                        f"Successfully deleted note {note_id} from merge request {merge_request_iid} in project {project_id}")
                    return True
            except aiohttp.ClientError as e:
                LOGGER.error(
                    f"Failed to delete note {note_id} from merge request {merge_request_iid} in project {project_id}: {e}")
                raise
