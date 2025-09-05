"""
Tasks for managing the laszershow.com deployment.
This file contains Invoke tasks for local development, testing, and deployment.
"""
import os
import time
from invoke import Collection, task
from laszershow import utils
from pathlib import Path

# Constants
PROJECT_ROOT = Path(__file__).parent

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def _get_env_or_exit(env_var, message=None):
    """Get environment variable or exit with error."""
    value = os.environ.get(env_var)
    if not value:
        print(f"❌ Error: {env_var} not set" + (f": {message}" if message else ""))
        exit(1)
    return value

@task
def get_commit_notes(c, staged_only=True):
    """
    Get the current git diff and save it to clipboard for easy commit notes.
    
    Args:
        c: Invoke context
        staged_only: If True, only include staged changes (default). If False, include all changes.
    """
    import subprocess
    import platform
    
    # Determine which diff command to use
    if staged_only:
        print("Getting diff for staged changes only...")
        diff_command = ["git", "diff", "--staged"]
    else:
        print("Getting diff for all changes...")
        diff_command = ["git", "diff"]
    
    try:
        # Get the git diff
        diff_output = subprocess.check_output(diff_command).decode('utf-8')
        
        if not diff_output:
            print("No changes detected in the diff!")
            return
        
        # Copy to clipboard based on operating system
        os_name = platform.system()
        
        if os_name == "Darwin":  # macOS
            clipboard_process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
            clipboard_process.communicate(diff_output.encode('utf-8'))
            print("✅ Diff copied to clipboard (macOS)")
            
        elif os_name == "Windows":
            subprocess.run(['clip'], input=diff_output.encode('utf-8'))
            print("✅ Diff copied to clipboard (Windows)")
            
        elif os_name == "Linux":
            # Try xclip first, then xsel if available
            try:
                clipboard_process = subprocess.Popen(['xclip', '-selection', 'clipboard'], 
                                                    stdin=subprocess.PIPE)
                clipboard_process.communicate(diff_output.encode('utf-8'))
                print("✅ Diff copied to clipboard (Linux - xclip)")
            except FileNotFoundError:
                try:
                    clipboard_process = subprocess.Popen(['xsel', '--clipboard', '--input'], 
                                                        stdin=subprocess.PIPE)
                    clipboard_process.communicate(diff_output.encode('utf-8'))
                    print("✅ Diff copied to clipboard (Linux - xsel)")
                except FileNotFoundError:
                    print("❌ Clipboard utilities (xclip or xsel) not found on this Linux system")
                    print("Install with: sudo apt-get install xclip or sudo apt-get install xsel")
                    # Print diff to console as fallback
                    print("\nDiff output (since clipboard copy failed):")
                    print(diff_output)
        else:
            print(f"❌ Unsupported operating system: {os_name}")
            # Print diff to console as fallback
            print("\nDiff output:")
            print(diff_output)
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Error getting git diff: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

@task
def list(c):
    """List all available tasks with organized sections."""    
    root = Collection.from_module(__import__(__name__))
    
    # Get all collections and their tasks
    collections = {}
    standalone_tasks = []
    
    # First identify collections and standalone tasks
    for name, obj in root.collections.items():
        collections[name] = []
        for task_name in obj.tasks:
            task_obj = obj.tasks[task_name]
            doc = task_obj.__doc__ or "No description"
            doc_first_line = doc.strip().split('\n')[0]
            collections[name].append((task_name, doc_first_line))
    
    # Get standalone tasks (those in the root namespace)
    for task_name, task_obj in root.tasks.items():
        # Check if this task is already in a collection
        in_collection = False
        for coll_tasks in collections.values():
            for coll_task_name, _ in coll_tasks:
                if task_name == coll_task_name:
                    in_collection = True
                    break
            if in_collection:
                break
                
        if not in_collection:
            doc = task_obj.__doc__ or "No description"
            doc_first_line = doc.strip().split('\n')[0]
            standalone_tasks.append((task_name, doc_first_line))
    
    # Print with nice formatting
    print("\n📋 \033[1mAvailable Tasks\033[0m\n")
    
    # Print standalone tasks first if any
    if standalone_tasks:
        print("🔹 \033[1mGeneral Tasks:\033[0m")
        for name, desc in sorted(standalone_tasks):
            print(f"  • \033[36m{name}\033[0m: {desc}")
        print()
    
    # Print collections
    for coll_name, tasks in sorted(collections.items()):
        if tasks:  # Only show collections with tasks
            print(f"🔹 \033[1m{coll_name.capitalize()} Tasks:\033[0m")
            for name, desc in sorted(tasks):
                # Get the full command name including the collection prefix
                full_name = f"{coll_name}.{name}"
                print(f"  • \033[36m{full_name}\033[0m: {desc}")
            print()
    
    # Print usage examples
    print("\033[1mExamples:\033[0m")
    if collections:
        coll = next(iter(collections.keys()))
        if collections[coll]:
            task = collections[coll][0][0]
            print(f"  inv {coll}.{task}")
    if standalone_tasks:
        task = standalone_tasks[0][0]
        print(f"  inv {task}")
    
    print("\nRun with --help for more details: inv [task] --help")


# =============================================================================
# DOCKER TASKS
# =============================================================================

@task
def build_image(c, env="dev"):
    """Build the Docker image for the project."""
    env_config = utils.validate_env(env)
    image_name = utils.get_docker_image_name(env_config)
    
    print(f"Building Docker image: {image_name}")
    c.run(f"docker build -t {image_name} .")
    print(f"✅ Successfully built Docker image: {image_name}")

@task
def push_image(c, env="dev"):
    """Push the Docker image to ECR."""
    env_config = utils.validate_env(env)
    image_name = utils.get_docker_image_name(env_config)
    ecr_repo = _get_env_or_exit("ECR_REPO", "ECR repository URL is required")
    
    # Log in to ECR
    print("Logging in to AWS ECR...")
    c.run("aws ecr get-login-password | docker login --username AWS --password-stdin $(echo $ECR_REPO | cut -d/ -f1)")
    
    # Tag the image for ECR
    ecr_tag = f"{ecr_repo}:{env_config['tag']}"
    c.run(f"docker tag {image_name} {ecr_tag}")
    
    # Push the image
    print(f"Pushing image to ECR: {ecr_tag}")
    c.run(f"docker push {ecr_tag}")
    print(f"✅ Successfully pushed image: {ecr_tag}")

# =============================================================================
# DEPLOYMENT TASKS
# =============================================================================

@task
def deploy(c, env="dev"):
    """Deploy the application to the specified environment."""
    env_config = utils.validate_env(env)
    print(f"Deploying to {env} environment...")
    
    # Build and push Docker image
    build_image(c, env)
    push_image(c, env)
    
    # Deploy to ECS if configured
    ecs_cluster = os.environ.get("ECS_CLUSTER")
    ecs_service = os.environ.get("ECS_SERVICE")
    
    if ecs_cluster and ecs_service:
        print(f"Updating ECS service: {ecs_service} in cluster: {ecs_cluster}")
        try:
            ecs = utils.get_boto3_client('ecs')
            response = ecs.update_service(
                cluster=ecs_cluster,
                service=ecs_service,
                forceNewDeployment=True
            )
            print(f"✅ Successfully initiated ECS deployment: {response['service']['serviceName']}")
        except Exception as e:
            print(f"❌ Error updating ECS service: {str(e)}")
            return False
    else:
        print("⚠️ ECS_CLUSTER or ECS_SERVICE not set, skipping ECS deployment")
    
    # Deploy to CDN if configured
    if os.environ.get('S3_BUCKET_NAME') or os.environ.get('CDN_DISTRIBUTION_ID'):
        deploy_cdn(c, env)
    
    print(f"✅ Deployment to {env} environment completed")
    return True

@task
def deploy_cdn(c, env="dev"):
    """Deploy static files to S3 and invalidate CloudFront cache."""
    env_config = utils.validate_env(env)
    print(f"Deploying static files to CDN for {env} environment...")
    
    # Check required env vars
    bucket_name = os.environ.get('S3_BUCKET_NAME')
    if not bucket_name:
        print("⚠️ S3_BUCKET_NAME not set, skipping S3 deployment")
        return False
    
    # Collect static files
    static_dir = PROJECT_ROOT / 'static'
    print(f"Collecting static files to {static_dir}...")
    c.run(f"python manage.py collectstatic --no-input")
    
    # Upload to S3
    print(f"Uploading static files to S3 bucket: {bucket_name}")
    try:
        s3 = utils.get_boto3_client('s3')
        
        # Upload files to S3
        for root, dirs, files in os.walk(static_dir):
            for file in files:
                file_path = os.path.join(root, file)
                s3_key = os.path.relpath(file_path, static_dir)
                
                print(f"Uploading: {s3_key}")
                s3.upload_file(
                    file_path,
                    bucket_name,
                    s3_key,
                    ExtraArgs={'CacheControl': 'max-age=86400'}
                )
        
        print("✅ Successfully uploaded static files to S3")
    except Exception as e:
        print(f"❌ Error uploading to S3: {str(e)}")
        return False
    
    # Invalidate CloudFront cache if needed
    distribution_id = os.environ.get('CDN_DISTRIBUTION_ID')
    if distribution_id:
        print(f"Invalidating CloudFront cache for distribution: {distribution_id}")
        cloudfront = utils.get_boto3_client('cloudfront')
        if cloudfront:
            try:
                response = cloudfront.create_invalidation(
                    DistributionId=distribution_id,
                    InvalidationBatch={
                        'Paths': {
                            'Quantity': 1,
                            'Items': ['/*']
                        },
                        'CallerReference': str(int(time.time()))
                    }
                )
                print("✅ CloudFront cache invalidation created successfully")
            except Exception as e:
                print(f"❌ Error invalidating CloudFront cache: {str(e)}")
                return False
        else:
            print("❌ Failed to create CloudFront client")
            return False
    else:
        print("⚠️ CDN_DISTRIBUTION_ID not set, skipping cache invalidation")
    
    return True

# =============================================================================
# VERIFICATION TASKS
# =============================================================================

@task
def verify(c, env="prod"):
    """Verify all required secrets are available."""
    env_config = utils.validate_env(env)
    
    with utils.load_environment_secrets(env_config):
        # Use the new comprehensive verification function
        if utils.verify_secrets():
            print("✅ All environment variables verified successfully")
            return True
        else:
            print("❌ Environment verification failed")
            return False
        
# =============================================================================
# LOCAL DEVELOPMENT TASKS
# =============================================================================

@task
def run_local(c, port=8000):
    """Run the Django development server locally."""
    print(f"Starting Django development server on port {port}...")
    c.run(f"python manage.py runserver 0.0.0.0:{port}", pty=True)

@task
def migrations(c):
    """Make and apply Django migrations."""
    print("Making migrations...")
    c.run("python manage.py makemigrations")
    print("Applying migrations...")
    c.run("python manage.py migrate")
    print("✅ Migrations completed")

@task
def test(c):
    """Run the test suite."""
    print("Running tests...")
    c.run("python manage.py test", pty=True)

@task
def init_local_env(c):
    """Initialize local environment with required settings."""
    print("Initializing local development environment...")
    
    # Check if .env file exists
    env_file = PROJECT_ROOT / '.env'
    if env_file.exists():
        print("⚠️ .env file already exists. Skipping initialization.")
        return
    
    # Create basic .env file with development settings
    env_contents = """
# Django settings
DEBUG=True
SECRET_KEY=development-secret-key-replace-in-production
ALLOWED_HOSTS=localhost,127.0.0.1

# Database settings
DATABASE_URL=sqlite:///db.sqlite3
    """
    
    with open(env_file, 'w') as f:
        f.write(env_contents.strip())
    
    print("✅ Created .env file with development settings")
    print("→ Remember to update SECRET_KEY for production environments!")

# =============================================================================
# COLLECTION REGISTRATION
# =============================================================================

# Main namespace
ns = Collection()
ns.add_task(list, 'list')
ns.add_task(get_commit_notes, 'commit-notes')

# Docker namespace
docker_ns = Collection('docker')
docker_ns.add_task(build_image, 'build')
docker_ns.add_task(push_image, 'push')

# Deployment namespace
deploy_ns = Collection('deploy')
deploy_ns.add_task(deploy, 'app')
deploy_ns.add_task(deploy_cdn, 'cdn')
deploy_ns.add_task(verify, 'verify')

# Local development namespace
local_ns = Collection('local')
local_ns.add_task(run_local, 'run')
local_ns.add_task(migrations, 'migrations')
local_ns.add_task(test, 'test')
local_ns.add_task(init_local_env, 'init')

# Add all namespaces to main namespace
ns.add_collection(docker_ns)
ns.add_collection(deploy_ns)
ns.add_collection(local_ns)