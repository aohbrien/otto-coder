import asyncio

from dotenv import load_dotenv

from research.gitlab_client import GitlabClientConfig, GitlabClient


async def _run_command(command: str):
    proc = await asyncio.create_subprocess_shell(
        command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await proc.communicate()
    return proc.returncode, stdout, stderr


async def _main():
    load_dotenv()
    cfg = GitlabClientConfig.from_env()
    client = GitlabClient(cfg)
    # repo_name = os.path.basename(os.getcwd())
    repo_name = (await _run_command('git remote get-url origin'))[1].decode('utf-8').strip().split('/')[-1].replace(
        '.git', '')
    all_projects = await client.list_projects()
    try:
        gl_project = [x for x in all_projects if x.name == repo_name][0]
    except IndexError:
        raise ValueError(f"Project {repo_name} not found")
    proj_branch = (await _run_command("git branch --show-current"))[1].decode('utf-8').strip()
    if proj_branch in ['main', 'master']:
        print("On main/master branch, exiting")
        return
    mrs = await client.list_merge_requests(str(gl_project.id))
    try:
        curr_mr = [mr for mr in mrs if mr.source_branch == proj_branch][0]
    except IndexError:
        raise ValueError(f"MR for branch {proj_branch} not found")
    pipelines = await client.get_merge_request_ci_pipelines(str(gl_project.id), curr_mr.iid)
    most_recent_pipeline = sorted(pipelines, key=lambda p: p.created_at, reverse=True)[0]
    if most_recent_pipeline.status == 'success':
        print("Most recent pipeline already succeeded, exiting")
        return
    pipeline_jobs = await client.get_pipeline_jobs(str(gl_project.id), most_recent_pipeline.id)
    failed_jobs = [job for job in pipeline_jobs if job.status == 'failed']
    failed_logs = []
    for job in failed_jobs:
        trace = await client.get_job_trace(str(gl_project.id), job.id)
        failed_lines = trace.split('\n\x1b[32;1m$')[-1].split('\n')
        failed_logs.append((job.name, failed_lines[-100:]))
    for job_name, log_lines in failed_logs:
        print(f"Job: {job_name}")
        for line in log_lines:
            print(line)
        print("\n\n")


if __name__ == '__main__':
    asyncio.run(_main())
