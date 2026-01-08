import asyncio
import textwrap

from dotenv import load_dotenv

from research.gitlab_client import GitlabClient, GitlabClientConfig
from research.gitlab_client_models import GitLabIssue
from research.libtmux_test import ClaudeTUI

"""
brainstorming

developing a feature:
1. come up with an idea for a feature, Gitlab issue?
2. clone the repo, create a feature branch from the latest in main
3. push the feature branch, create a merge request
4. Have Claude Opus in planning mode come up with a plan for the feature
    - implementation
    - tests 
5. Have Claude Opus in skip permissions mode develop the feature
6. Have Claude Sonnet in skip permissions fix the static analysis issues
7. Have Claude Opus in skip permissions mode write tests
8. Have Claude Sonnet in skip permissions mode fix the static analysis issues
9. Have Claude Sonnet in skip permissions mode fix the failing tests
10. If the tests have been failing for more than 5 iterations, have Claude Opus in skip permissions mode fix the failing tests
11. Have Claude Sonnet in skip permissions mode fix the static analysis issues
12. Write a commit message, push the changes to the feature branch
13. Have claude sonnet in skip permissions mode fix any failing CI/CD checks

"""


class OttoApp:

    def __init__(
        self,
        claude: ClaudeTUI,
        gitlab: GitlabClient,
    ):
        self.claude = claude
        self.gitlab = gitlab

    def gitlab_issue_to_branch_name(self, issue: GitLabIssue) -> str:
        issue_name = issue.title.lower().replace(' ', '-').replace('/', '-').replace(':', '-').replace('.', '-')[:50]
        new_branch = f'{issue.iid}-{issue_name}'
        return new_branch

    def gitlab_issue_to_prompt(self, issue: GitLabIssue) -> str:
        prompt = textwrap.dedent(f"""
        Here is a Gitlab issue I want you to work on:
        ```
        Issue: {issue.title}
        Description: {issue.description}
        ```
        
        Please create a solid plan to implement this feature, including but not limited to:
        - Breaking the implementation into smaller tasks
        - Writing tests for the feature
        """)
        return prompt

    async def develop_feature(self, gitlab_project_id: str, issue_iid: int):
        project_issues = await self.gitlab.get_project_issues(gitlab_project_id)
        issue = [i for i in project_issues if i.iid == issue_iid][0]
        new_branch = self.gitlab_issue_to_branch_name(issue)
        issue_prompt = self.gitlab_issue_to_prompt(issue)
        print()


async def otto_app_factory() -> OttoApp:
    load_dotenv()
    claude = ClaudeTUI()
    gitlab_cfg = GitlabClientConfig.from_env()
    gitlab = GitlabClient(gitlab_cfg)
    app = OttoApp(claude=claude, gitlab=gitlab)
    return app


async def _main():
    app = await otto_app_factory()
    wat_proj_id, wat_dummy_issue_iid = '2', 32
    await app.develop_feature(wat_proj_id, wat_dummy_issue_iid)


if __name__ == '__main__':
    asyncio.run(_main())
