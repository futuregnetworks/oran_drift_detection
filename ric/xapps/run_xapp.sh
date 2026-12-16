#!/bin/bash

#docker-compose exec python_xapp_runner ./kpm_mon_xapp_v2.py --metrics=DRB.UEThpDl,DRB.UEThpUl --kpm_report_style=5
docker-compose exec python_xapp_runner ./kpm_mon_xapp_v2_test1.py --metrics=DRB.UEThpDl,DRB.UEThpUl --kpm_report_style=5


