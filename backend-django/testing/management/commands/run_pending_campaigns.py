import random
import time
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from testing.models import CampagneTest, ResultatTest
from testing.services import (
    create_result_for_campaign,
    get_load_testing_paths,
    parse_locust_stats_csv,
    run_locust_for_campaign,
)
from users.models import CustomUser


class Command(BaseCommand):
    help = 'Run pending campaigns one by one for a specific user using the existing Locust workflow.'

    def add_arguments(self, parser):
        parser.add_argument('--user-id', type=int, required=True, help='ID of the user whose pending campaigns should be executed.')
        parser.add_argument('--limit', type=int, default=10, help='Maximum number of pending campaigns to process.')
        parser.add_argument('--campaign-ids', nargs='*', type=int, default=None, help='Optional list of campaign IDs to run.')
        parser.add_argument('--max-duration', type=int, default=None, help='Ignore campaigns with duration greater than this value.')
        parser.add_argument('--max-users', type=int, default=None, help='Ignore campaigns with number_of_users greater than this value.')
        parser.add_argument('--delay', type=float, default=0, help='Seconds to wait between campaigns.')
        parser.add_argument('--dry-run', action='store_true', help='Show which campaigns would be executed without running them.')

    def handle(self, *args, **options):
        user_id = options['user_id']
        limit = options['limit']
        campaign_ids = options['campaign_ids']
        max_duration = options['max_duration']
        max_users = options['max_users']
        delay = options['delay']
        dry_run = options['dry_run']

        if limit <= 0:
            raise CommandError('The --limit value must be greater than 0.')
        if delay < 0:
            raise CommandError('The --delay value must be greater than or equal to 0.')
        if max_duration is not None and max_duration <= 0:
            raise CommandError('The --max-duration value must be greater than 0.')
        if max_users is not None and max_users <= 0:
            raise CommandError('The --max-users value must be greater than 0.')

        try:
            user = CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist as exc:
            raise CommandError(f'No user found with id {user_id}.') from exc

        queryset = CampagneTest.objects.filter(user=user, status=CampagneTest.Status.PENDING).select_related('user', 'api', 'endpoint').order_by('duration', 'id')
        if campaign_ids:
            queryset = queryset.filter(id__in=campaign_ids)

        campaigns_found = list(queryset)
        selected_campaigns = []
        ignored_campaigns = []

        for campaign in campaigns_found:
            if max_duration is not None and campaign.duration > max_duration:
                ignored_campaigns.append((campaign, 'duration filter'))
                continue
            if max_users is not None and campaign.number_of_users > max_users:
                ignored_campaigns.append((campaign, 'user count filter'))
                continue
            if campaign.user_id != user.id:
                ignored_campaigns.append((campaign, 'user mismatch'))
                continue
            if campaign.api_id is None or campaign.endpoint_id is None:
                ignored_campaigns.append((campaign, 'missing api or endpoint'))
                continue
            if campaign.endpoint is None:
                ignored_campaigns.append((campaign, 'missing endpoint'))
                continue
            if campaign.api is None:
                ignored_campaigns.append((campaign, 'missing api'))
                continue
            if campaign.endpoint.api_id != campaign.api_id:
                ignored_campaigns.append((campaign, 'endpoint/api mismatch'))
                continue
            if campaign.endpoint.api_id != campaign.api.id:
                ignored_campaigns.append((campaign, 'endpoint/api mismatch'))
                continue
            if campaign.endpoint.api.user_id != user.id:
                ignored_campaigns.append((campaign, 'endpoint ownership mismatch'))
                continue
            if campaign.api.user_id != user.id:
                ignored_campaigns.append((campaign, 'api ownership mismatch'))
                continue
            if campaign.number_of_users <= 0:
                ignored_campaigns.append((campaign, 'invalid number_of_users'))
                continue
            if campaign.spawn_rate <= 0:
                ignored_campaigns.append((campaign, 'invalid spawn_rate'))
                continue
            if campaign.duration <= 0:
                ignored_campaigns.append((campaign, 'invalid duration'))
                continue
            if campaign.spawn_rate > campaign.number_of_users:
                ignored_campaigns.append((campaign, 'spawn_rate > number_of_users'))
                continue

            selected_campaigns.append(campaign)
            if len(selected_campaigns) >= limit:
                break

        self.stdout.write(self.style.SUCCESS(f'Campaigns found: {len(campaigns_found)}'))
        self.stdout.write(self.style.SUCCESS(f'Campaigns selected: {len(selected_campaigns)}'))

        if dry_run:
            self.stdout.write(self.style.WARNING('Dry run: no campaigns were executed.'))
            for campaign in selected_campaigns:
                self.stdout.write(
                    self.style.WARNING(f"- would run #{campaign.id} | {campaign.name} | users={campaign.number_of_users} | spawn={campaign.spawn_rate} | duration={campaign.duration}s")
                )
            self.stdout.write(self.style.SUCCESS('Campaigns executed: 0'))
            self.stdout.write(self.style.SUCCESS('Campaigns succeeded: 0'))
            self.stdout.write(self.style.SUCCESS('Campaigns failed: 0'))
            self.stdout.write(self.style.SUCCESS(f'Campaigns ignored: {len(ignored_campaigns)}'))
            self.stdout.write(self.style.SUCCESS('Total duration: 0s'))
            self.stdout.write(self.style.SUCCESS('Result IDs created: []'))
            return

        started_at = timezone.now()
        executed_campaigns = []
        successful_campaigns = []
        failed_campaigns = []
        result_ids = []

        try:
            for campaign in selected_campaigns:
                self.stdout.write(self.style.WARNING(f'Running campaign #{campaign.id}: {campaign.name}'))
                campaign.status = CampagneTest.Status.RUNNING
                campaign.started_at = timezone.now()
                campaign.save(update_fields=['status', 'started_at'])

                try:
                    backend_root, _, csv_prefix = get_load_testing_paths(campaign)
                    campaign.csv_prefix = str(csv_prefix)
                    campaign.save(update_fields=['csv_prefix'])

                    run_locust_for_campaign(campaign, csv_prefix)
                    stats = parse_locust_stats_csv(campaign, csv_prefix)
                    result = create_result_for_campaign(campaign, stats)

                    campaign.status = CampagneTest.Status.COMPLETED
                    campaign.ended_at = timezone.now()
                    campaign.save(update_fields=['status', 'ended_at'])

                    successful_campaigns.append(campaign)
                    result_ids.append(result.id)
                    executed_campaigns.append(campaign)
                    self.stdout.write(self.style.SUCCESS(f'Completed campaign #{campaign.id}; result #{result.id}'))
                except Exception as exc:
                    campaign.status = CampagneTest.Status.FAILED
                    campaign.ended_at = timezone.now()
                    campaign.save(update_fields=['status', 'ended_at'])
                    failed_campaigns.append((campaign, str(exc)))
                    executed_campaigns.append(campaign)
                    self.stdout.write(self.style.ERROR(f'Campaign #{campaign.id} failed: {exc}'))

                if delay > 0 and campaign is not selected_campaigns[-1]:
                    time.sleep(delay)
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING('Interrupted by user. Stopping before the next campaign.'))

        total_duration = (timezone.now() - started_at).total_seconds()

        self.stdout.write(self.style.SUCCESS(f'Campaigns executed: {len(executed_campaigns)}'))
        self.stdout.write(self.style.SUCCESS(f'Campaigns succeeded: {len(successful_campaigns)}'))
        self.stdout.write(self.style.SUCCESS(f'Campaigns failed: {len(failed_campaigns)}'))
        self.stdout.write(self.style.SUCCESS(f'Campaigns ignored: {len(ignored_campaigns)}'))
        self.stdout.write(self.style.SUCCESS(f'Total duration: {total_duration:.2f}s'))
        self.stdout.write(self.style.SUCCESS(f'Result IDs created: {result_ids}'))
