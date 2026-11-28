{{- define "pos-backend.name" -}}
{{- $prefix := default .root.Values.nameOverride .root.Values.fullnameOverride -}}
{{- if $prefix -}}
{{- printf "%s-%s" ($prefix | trunc 52 | trimSuffix "-") .key | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- .key -}}
{{- end -}}
{{- end -}}
