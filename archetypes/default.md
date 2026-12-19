---
title: "{{ replace .Name "-" " " | title }}"
author: 王致远
date: '{{ .Date | time.Format "2006-01-02" }}'
slug: {{ .Name }}
categories:
  - 
---

