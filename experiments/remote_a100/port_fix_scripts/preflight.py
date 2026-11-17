import os,sys,json,sqlite3,hashlib
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3]
RUN=Path('/tmp/ac_port_fix_run').read_text().strip();RUN=Path(RUN)
launch=json.loads((RUN/'private/original_launch.json').read_text())
os.environ.clear();os.environ.update(launch['environment'])
os.environ['DJANGO_SETTINGS_MODULE']='label_studio.core.settings.label_studio'
package=ROOT/'experiments/remote_a100/runtime/review-env/lib/python3.12/site-packages/label_studio'
sys.path.insert(0,str(package))
# The existing secret file is required; importing settings must not initialize one.
assert (Path(os.environ['LABEL_STUDIO_BASE_DATA_DIR'])/'.env').is_file()
from django.conf import settings
names=['HOSTNAME','FRONTEND_HOSTNAME','DOMAIN_FROM_REQUEST','ALLOWED_HOSTS','CSRF_TRUSTED_ORIGINS','CORS_ALLOW_ALL_ORIGINS',
 'SESSION_COOKIE_NAME','SESSION_COOKIE_DOMAIN','SESSION_COOKIE_SECURE','SESSION_COOKIE_SAMESITE','CSRF_COOKIE_NAME',
 'CSRF_COOKIE_DOMAIN','CSRF_COOKIE_SECURE','CSRF_COOKIE_SAMESITE','USE_X_FORWARDED_HOST','USE_X_FORWARDED_PORT','SECURE_PROXY_SSL_HEADER','SESSION_ENGINE']
effective={k:getattr(settings,k,None) for k in names}
db=Path(os.environ['LABEL_STUDIO_DATABASE_NAME'])
assert Path(settings.DATABASES['default']['NAME'])==db
settings.DATABASES['default']['NAME']=db.as_uri()+'?mode=ro'
settings.DATABASES['default'].setdefault('OPTIONS',{})['uri']=True
import django
django.setup()
from django.db import connections
from django.db.migrations.executor import MigrationExecutor
conn=connections['default'];executor=MigrationExecutor(conn)
plan=executor.migration_plan(executor.loader.graph.leaf_nodes())
assert not plan,'Restart refused: unapplied migrations exist'
from users.models import User
assert User.objects.filter(email=launch['environment']['LABEL_STUDIO_USERNAME']).count()==1
print(datetime.now(timezone.utc).isoformat(),'read-only migration plan empty; existing launch account verified',flush=True)
report={'migration_plan_count':len(plan),'database_opened_read_only':True,'existing_account_verified':True,'effective_settings':effective}
(RUN/'preflight.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
conn.close()
