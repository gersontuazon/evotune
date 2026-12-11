"""Initial EvoTune schema"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime, timezone
from uuid import uuid4


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('datasets',
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('split', sa.String(), nullable=True),
        sa.Column('record_count', sa.Integer(), nullable=False),
        sa.Column('checksum', sa.String(), nullable=False),
        sa.Column('source_filename', sa.String(), nullable=True),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_table('providers',
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('base_url', sa.String(), nullable=True),
        sa.Column('options_json', sa.JSON(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    op.create_table('schema_version',
        sa.Column('version', sa.String(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('version')
    )
    op.create_table('dataset_records',
        sa.Column('dataset_id', sa.String(), nullable=False),
        sa.Column('record_key', sa.String(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('split', sa.String(), nullable=True),
        sa.Column('input', sa.Text(), nullable=False),
        sa.Column('expected_json', sa.JSON(), nullable=False),
        sa.Column('metadata_json', sa.JSON(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('dataset_id', 'record_key')
    )
    op.create_table('experiments',
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('engine', sa.String(), nullable=False),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('model', sa.String(), nullable=False),
        sa.Column('dataset_id', sa.String(), nullable=False),
        sa.Column('holdout_dataset_id', sa.String(), nullable=True),
        sa.Column('config_json', sa.JSON(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('stop_reason', sa.String(), nullable=True),
        sa.Column('error', sa.String(), nullable=True),
        sa.Column('current_generation', sa.Integer(), nullable=False),
        sa.Column('result_json', sa.JSON(), nullable=True),
        sa.Column('metrics_json', sa.JSON(), nullable=True),
        sa.Column('ledger_state_json', sa.JSON(), nullable=True),
        sa.Column('event_seq', sa.Integer(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['holdout_dataset_id'], ['datasets.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_experiments_dataset_id'), 'experiments', ['dataset_id'], unique=False)
    op.create_index(op.f('ix_experiments_holdout_dataset_id'), 'experiments', ['holdout_dataset_id'], unique=False)
    op.create_index(op.f('ix_experiments_status'), 'experiments', ['status'], unique=False)
    op.create_table('artifacts',
        sa.Column('kind', sa.String(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('experiment_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('experiment_id', 'kind')
    )
    op.create_table('budget_ledger',
        sa.Column('category', sa.String(), nullable=False),
        sa.Column('cost_usd', sa.Double(), nullable=False),
        sa.Column('tokens', sa.Integer(), nullable=False),
        sa.Column('model_calls', sa.Integer(), nullable=False),
        sa.Column('cache_hits', sa.Integer(), nullable=False),
        sa.Column('limits_json', sa.JSON(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('experiment_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('experiment_id', 'category')
    )
    op.create_table('candidates',
        sa.Column('candidate_key', sa.String(), nullable=False),
        sa.Column('generation', sa.Integer(), nullable=False),
        sa.Column('parent_ids_json', sa.JSON(), nullable=False),
        sa.Column('operator', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('fitness', sa.Double(), nullable=True),
        sa.Column('feasible', sa.Boolean(), nullable=False),
        sa.Column('quality', sa.Double(), nullable=True),
        sa.Column('mean_tokens', sa.Double(), nullable=True),
        sa.Column('mean_cost_usd', sa.Double(), nullable=True),
        sa.Column('fingerprint', sa.String(), nullable=False),
        sa.Column('config_json', sa.JSON(), nullable=False),
        sa.Column('violations_json', sa.JSON(), nullable=False),
        sa.Column('is_baseline', sa.Boolean(), nullable=False),
        sa.Column('is_elite', sa.Boolean(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('experiment_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('experiment_id', 'candidate_key')
    )
    op.create_table('checkpoints',
        sa.Column('generation', sa.Integer(), nullable=False),
        sa.Column('state_json', sa.JSON(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('experiment_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('experiment_id', 'generation')
    )
    op.create_table('event_logs',
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('type', sa.String(), nullable=False),
        sa.Column('generation', sa.Integer(), nullable=False),
        sa.Column('payload_json', sa.JSON(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('experiment_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('experiment_id', 'seq')
    )
    op.create_table('generations',
        sa.Column('index', sa.Integer(), nullable=False),
        sa.Column('stats_json', sa.JSON(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('experiment_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('experiment_id', 'index')
    )
    op.create_table('metrics',
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('value', sa.Double(), nullable=False),
        sa.Column('source', sa.String(), nullable=True),
        sa.Column('generation', sa.Integer(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('experiment_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('experiment_id', 'generation', 'name')
    )
    op.create_table('evaluations',
        sa.Column('candidate_id', sa.String(), nullable=False),
        sa.Column('split', sa.String(), nullable=False),
        sa.Column('aggregate_json', sa.JSON(), nullable=False),
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['candidate_id'], ['candidates.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('candidate_id', 'split')
    )

    version_table = sa.table(
        "schema_version", sa.column("id", sa.String()), sa.column("version", sa.String()),
        sa.column("created_at", sa.DateTime()), sa.column("updated_at", sa.DateTime()),
    )
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    op.bulk_insert(version_table, [
        {"id": str(uuid4()), "version": revision, "created_at": now, "updated_at": now},
    ])


def downgrade():
    op.drop_table('evaluations')
    op.drop_table('metrics')
    op.drop_table('generations')
    op.drop_table('event_logs')
    op.drop_table('checkpoints')
    op.drop_table('candidates')
    op.drop_table('budget_ledger')
    op.drop_table('artifacts')
    op.drop_index(op.f('ix_experiments_status'), table_name='experiments')
    op.drop_index(op.f('ix_experiments_holdout_dataset_id'), table_name='experiments')
    op.drop_index(op.f('ix_experiments_dataset_id'), table_name='experiments')
    op.drop_table('experiments')
    op.drop_table('dataset_records')
    op.drop_table('schema_version')
    op.drop_table('providers')
    op.drop_table('datasets')
